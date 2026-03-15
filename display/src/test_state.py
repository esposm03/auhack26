import time
from unittest.mock import MagicMock, patch

import pytest

import common
import questions
from state import MultipleChoiceQuestion, SliderQuestion, StateMachine


@pytest.fixture
def queues():
    """Provides isolated mock queues for each test."""
    return MagicMock(), MagicMock(), MagicMock()


@pytest.fixture
def sm(queues):
    """Provides a fresh StateMachine instance with mocked delays and tasks."""
    incoming, to_frontend, to_controllers = queues

    with patch("asyncio.create_task"), patch.object(StateMachine, "driver"):
        sm = StateMachine(incoming, to_frontend, to_controllers)

    # Mock `delay` so we can inspect what it schedules without waiting
    sm.delay = MagicMock()
    return sm


def test_waiting_controller_join(sm):
    event = common.ControllerJoinEvent(color="red")

    fe_cmds, ctrl_cmds = sm.handle_waiting(event)

    # Check state updates
    assert "red" in sm.scoreboard
    assert sm.scoreboard["red"] == 0

    # Check emitted commands
    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.ScoreUpdateCmd)
    assert fe_cmds[0].user == "red"
    assert fe_cmds[0].score == 0
    assert len(ctrl_cmds) == 0


def test_waiting_start_game(sm):
    event = common.StartGameEvent()

    fe_cmds, ctrl_cmds = sm.handle_waiting(event)

    assert sm.game_state == "starting"
    assert len(fe_cmds) == 0

    # Check that it scheduled a PickQuestionEvent 5 seconds in the future
    sm.delay.assert_called_once()
    args, kwargs = sm.delay.call_args
    assert args[0] == 5
    assert isinstance(args[1], common.PickQuestionEvent)


def test_starting_pick_question(sm, monkeypatch):
    def fake_generate_question():
        return questions.GeneratedMultipleChoiceQuestion(
            kind="multiple_choice",
            text="Foo bar baz?",
            choices=["x", "y"],
            correct=1,
        )

    monkeypatch.setattr(questions, "generate_question", fake_generate_question)

    sm.game_state = "starting"
    event = common.PickQuestionEvent()

    fe_cmds, ctrl_cmds = sm.handle_starting(event)

    assert sm.game_state == "questioning"
    assert sm.question is not None
    assert sm.question.text == "Foo bar baz?"

    assert len(fe_cmds) == 2
    assert isinstance(fe_cmds[0], common.TimerCmd)
    assert isinstance(fe_cmds[1], common.ShowQuestionCmd)
    assert fe_cmds[1].question["kind"] == "multiple_choice"
    assert fe_cmds[1].question["text"] == "Foo bar baz?"
    assert fe_cmds[1].question["choices"] == ["x", "y"]

    assert len(ctrl_cmds) == 0

    # Check that timers and TimeUpEvent were scheduled
    assert sm.delay.call_count == sm.question.max_time


def test_questioning_button_pressed(sm):
    sm.game_state = "questioning"
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B", "C", "D"],
        correct=1,
        asked_at=time.time() - 1,
        max_time=5,
    )
    event = common.ButtonPressedEvent(color="blue", button="A")

    fe_cmds, ctrl_cmds = sm.handle_questioning(event)

    assert "blue" in sm.choices
    assert sm.choices["blue"]["answer_idx"] == 0

    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.PlayerMadeChoiceCmd)
    assert fe_cmds[0].player == "blue"


def test_questioning_correct_answer_updates_score_immediately(sm):
    sm.game_state = "questioning"
    sm.scoreboard = {"blue": 0}
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B", "C", "D"],
        correct=1,
        asked_at=time.time() - 1,
        max_time=15,
    )

    fe_cmds, _ = sm.handle_questioning(
        common.ButtonPressedEvent(color="blue", button="B")
    )

    assert sm.scoreboard["blue"] > 0
    assert len(fe_cmds) == 2
    assert isinstance(fe_cmds[0], common.PlayerMadeChoiceCmd)
    assert isinstance(fe_cmds[1], common.ScoreUpdateCmd)
    assert fe_cmds[1].user == "blue"
    assert fe_cmds[1].score == sm.scoreboard["blue"]


def test_questioning_numeric_button_payload(sm):
    sm.game_state = "questioning"
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B", "C", "D"],
        correct=2,
        asked_at=time.time() - 1,
        max_time=15,
    )

    fe_cmds, _ = sm.handle_questioning(
        common.ButtonPressedEvent(color="blue", button="2")
    )

    assert "blue" in sm.choices
    assert sm.choices["blue"]["answer_idx"] == 2
    assert isinstance(fe_cmds[0], common.PlayerMadeChoiceCmd)


def test_questioning_time_up(sm):
    sm.game_state = "questioning"

    # Setup mock question and a mock choice to calculate points
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B"],
        correct=0,
        asked_at=time.time() - 5,
        max_time=30,
    )

    sm.scoreboard = {"blue": 0}
    sm.choices = {"blue": {"answer_idx": 0, "when": time.time()}}

    event = common.TimeUpEvent()
    fe_cmds, ctrl_cmds = sm.handle_questioning(event)

    assert sm.game_state == "showing_score"
    # Score should be updated (10 * 30 - 5 = 295)
    assert sm.scoreboard["blue"] > 0

    assert len(fe_cmds) == 2
    assert isinstance(fe_cmds[0], common.ScoreboardCmd)
    assert fe_cmds[0].scoreboard["blue"] == sm.scoreboard["blue"]
    assert isinstance(fe_cmds[1], common.RevealAnswerCmd)
    assert fe_cmds[1].reveal["kind"] == "multiple_choice"
    assert fe_cmds[1].reveal["correct_index"] == 0

    # Check that SendScoreboardEvent was scheduled
    sm.delay.assert_called_once()
    args, _ = sm.delay.call_args
    assert args[0] == 1
    assert isinstance(args[1], common.SendScoreboardEvent)


def test_showing_score_send_scoreboard(sm):
    sm.game_state = "showing_score"
    sm.scoreboard = {"blue": 10, "red": 5}
    sm.num_remaining_questions = 1
    event = common.SendScoreboardEvent()

    fe_cmds, ctrl_cmds = sm.handle_showing_score(event)

    assert sm.num_remaining_questions == 0
    assert len(fe_cmds) == 2
    assert isinstance(fe_cmds[0], common.ScoreboardCmd)
    assert fe_cmds[0].scoreboard == {"blue": 10, "red": 5}
    assert isinstance(fe_cmds[1], common.ShowScoreCmd)
    assert len(ctrl_cmds) == 0

    sm.delay.assert_called_once()
    args, _ = sm.delay.call_args
    assert args[0] == 5
    assert isinstance(args[1], common.PickQuestionEvent)


def test_game_finished_go_to_waiting(sm):
    sm.game_state = "game_finished"
    sm.scoreboard = {"blue": 25, "red": 11}
    sm.num_remaining_questions = 0
    sm.question = SliderQuestion(
        text="Q",
        min_value=0.0,
        max_value=100.0,
        step=1.0,
        unit="%",
        correct=10.0,
        asked_at=time.time() - 1,
        max_time=5,
    )
    sm.choices = {"blue": {"slider_percent": 10.0, "slider_value": 10.0}}
    event = common.GoToWaitingEvent()

    fe_cmds, ctrl_cmds = sm.handle_game_finished(event)

    assert sm.game_state == "waiting"
    assert sm.scoreboard == {"blue": 0, "red": 0}
    assert sm.num_remaining_questions == 4
    assert sm.question is None
    assert sm.choices == {}
    assert len(fe_cmds) == 2
    assert isinstance(fe_cmds[0], common.SetStateWaitingCmd)
    assert isinstance(fe_cmds[1], common.ScoreboardCmd)
    assert fe_cmds[1].scoreboard == {"blue": 0, "red": 0}
    assert len(ctrl_cmds) == 0


def test_unhandled_event_returns_empty(sm):
    sm.game_state = "waiting"
    # PickQuestionEvent is not valid in waiting state
    event = common.PickQuestionEvent()

    fe_cmds, ctrl_cmds = sm.handle_waiting(event)

    assert len(fe_cmds) == 0
    assert len(ctrl_cmds) == 0


def test_questioning_unregistered_user_time_up(sm):
    sm.game_state = "questioning"
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B"],
        correct=0,
        asked_at=time.time() - 5,
        max_time=30,
    )

    sm.scoreboard = {}
    sm.choices = {"ghost": {"answer_idx": 0, "when": time.time()}}

    event = common.TimeUpEvent()
    sm.handle_questioning(event)

    assert "ghost" in sm.scoreboard
    assert sm.scoreboard["ghost"] > 0


def test_showing_score_game_ends(sm):
    sm.game_state = "showing_score"
    sm.scoreboard = {"blue": 10, "red": 5}
    sm.num_remaining_questions = 0
    event = common.SendScoreboardEvent()

    fe_cmds, ctrl_cmds = sm.handle_showing_score(event)

    assert sm.game_state == "game_finished"
    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.GameOverCmd)
    assert fe_cmds[0].winner == "blue"
    assert len(ctrl_cmds) == 0

    sm.delay.assert_called_once()
    args, _ = sm.delay.call_args
    assert args[0] == 15
    assert isinstance(args[1], common.GoToWaitingEvent)


def test_questioning_multiple_button_presses(sm):
    sm.game_state = "questioning"
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B", "C", "D"],
        correct=1,
        asked_at=time.time() - 1,
        max_time=5,
    )
    event1 = common.ButtonPressedEvent(color="blue", button="A")
    event2 = common.ButtonPressedEvent(color="blue", button="B")

    sm.handle_questioning(event1)
    first_choice_time = sm.choices["blue"]["when"]

    sm.handle_questioning(event2)

    assert sm.choices["blue"]["answer_idx"] == 0
    assert sm.choices["blue"]["when"] == first_choice_time


def test_questioning_invalid_button(sm):
    sm.game_state = "questioning"
    sm.question = MultipleChoiceQuestion(
        text="Q",
        choices=["A", "B", "C", "D"],
        correct=1,
        asked_at=time.time() - 1,
        max_time=5,
    )

    event = common.ButtonPressedEvent(color="blue", button="Z")
    sm.handle_questioning(event)

    assert "blue" not in sm.choices


def test_questioning_slider_value(sm):
    sm.game_state = "questioning"
    sm.question = SliderQuestion(
        text="Q",
        min_value=0.0,
        max_value=200.0,
        step=1.0,
        unit="MW",
        correct=100.0,
        asked_at=time.time() - 1,
        max_time=5,
    )

    fe_cmds, _ = sm.handle_questioning(
        common.SliderValueEvent(color="blue", value=25.0)
    )

    assert "blue" in sm.choices
    assert sm.choices["blue"]["slider_percent"] == 25.0
    assert sm.choices["blue"]["slider_value"] == 50.0
    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.PlayerMadeChoiceCmd)


def test_questioning_slider_scoring(sm):
    sm.game_state = "questioning"
    sm.question = SliderQuestion(
        text="Q",
        min_value=0.0,
        max_value=100.0,
        step=1.0,
        unit="%",
        correct=80.0,
        asked_at=time.time() - 1,
        max_time=10,
    )
    sm.scoreboard = {"near": 0, "far": 0}
    sm.choices = {
        "near": {"slider_percent": 80.0, "slider_value": 80.0, "when": time.time()},
        "far": {"slider_percent": 20.0, "slider_value": 20.0, "when": time.time()},
    }

    fe_cmds, _ = sm.handle_questioning(common.TimeUpEvent())

    assert sm.scoreboard["near"] > sm.scoreboard["far"]
    assert isinstance(fe_cmds[0], common.ScoreboardCmd)
    assert isinstance(fe_cmds[1], common.RevealAnswerCmd)
    assert fe_cmds[1].reveal["kind"] == "slider"
    assert fe_cmds[1].reveal["correct_value"] == 80.0
