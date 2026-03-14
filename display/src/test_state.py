import asyncio
import time
from unittest.mock import MagicMock, patch

import pytest

import common
from state import StateMachine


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


def test_starting_pick_question(sm):
    sm.game_state = "starting"
    event = common.PickQuestionEvent()

    fe_cmds, ctrl_cmds = sm.handle_starting(event)

    assert sm.game_state == "questioning"
    assert sm.question is not None
    assert sm.question.text == "Foo?"

    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.ShowQuestionCmd)
    assert fe_cmds[0].question == "Foo bar baz?"

    # Check that timers and TimeUpEvent were scheduled
    assert sm.delay.call_count == sm.question.max_time


def test_questioning_button_pressed(sm):
    sm.game_state = "questioning"
    event = common.ButtonPressedEvent(color="blue", button="A")

    fe_cmds, ctrl_cmds = sm.handle_questioning(event)

    assert "blue" in sm.choices
    assert sm.choices["blue"]["btn"] == "A"

    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.PlayerMadeChoiceCmd)
    assert fe_cmds[0].player == "blue"


def test_questioning_time_up(sm):
    sm.game_state = "questioning"

    # Setup mock question and a mock choice to calculate points
    sm.question = MagicMock()
    sm.question.max_time = 30
    sm.question.asked_at = time.time() - 5  # Asked 5 seconds ago

    sm.scoreboard = {"blue": 0}
    sm.choices = {"blue": {"btn": "A", "when": time.time()}}

    event = common.TimeUpEvent()
    fe_cmds, ctrl_cmds = sm.handle_questioning(event)

    assert sm.game_state == "showing_score"
    # Score should be updated (10 * 30 - 5 = 295)
    assert sm.scoreboard["blue"] > 0

    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.ShowScoreCmd)

    # Check that SendScoreboardEvent was scheduled
    sm.delay.assert_called_once()
    args, _ = sm.delay.call_args
    assert args[0] == 1
    assert isinstance(args[1], common.SendScoreboardEvent)


def test_showing_score_send_scoreboard(sm):
    sm.game_state = "showing_score"
    sm.num_remaining_questions = 1
    event = common.SendScoreboardEvent()

    fe_cmds, ctrl_cmds = sm.handle_showing_score(event)

    assert sm.num_remaining_questions == 0
    assert len(fe_cmds) == 1
    assert isinstance(fe_cmds[0], common.ShowScoreCmd)

    sm.delay.assert_called_once()
    args, _ = sm.delay.call_args
    assert args[0] == 5
    assert isinstance(args[1], common.PickQuestionEvent)


def test_game_finished_go_to_waiting(sm):
    sm.game_state = "game_finished"
    event = common.GoToWaitingEvent()

    fe_cmds, ctrl_cmds = sm.handle_game_finished(event)

    assert sm.game_state == "waiting"
    assert len(fe_cmds) == 0
    assert len(ctrl_cmds) == 0


def test_unhandled_event_returns_empty(sm):
    sm.game_state = "waiting"
    # PickQuestionEvent is not valid in waiting state
    event = common.PickQuestionEvent()

    fe_cmds, ctrl_cmds = sm.handle_waiting(event)

    assert len(fe_cmds) == 0
    assert len(ctrl_cmds) == 0


@pytest.mark.xfail(raises=KeyError, reason="Bug: KeyError when user not in scoreboard")
def test_questioning_unregistered_user_time_up(sm):
    sm.game_state = "questioning"
    sm.question = MagicMock()
    sm.question.max_time = 30
    sm.question.asked_at = time.time() - 5

    sm.scoreboard = {}
    sm.choices = {"ghost": {"btn": "A", "when": time.time()}}

    event = common.TimeUpEvent()
    sm.handle_questioning(event)


@pytest.mark.xfail(reason="Bug: Game never transitions to game_finished")
def test_showing_score_game_ends(sm):
    sm.game_state = "showing_score"
    sm.num_remaining_questions = 0
    event = common.SendScoreboardEvent()

    sm.handle_showing_score(event)

    assert sm.game_state == "game_finished"


def test_questioning_multiple_button_presses(sm):
    sm.game_state = "questioning"
    event1 = common.ButtonPressedEvent(color="blue", button="A")
    event2 = common.ButtonPressedEvent(color="blue", button="B")

    sm.handle_questioning(event1)
    first_choice_time = sm.choices["blue"]["when"]

    sm.handle_questioning(event2)

    assert sm.choices["blue"]["btn"] == "A"
    assert sm.choices["blue"]["when"] == first_choice_time


@pytest.mark.xfail(reason="TODO: Invalid choices are currently accepted")
def test_questioning_invalid_button(sm):
    sm.game_state = "questioning"
    sm.question = MagicMock()
    sm.question.choices = ["A", "B", "C", "D"]

    event = common.ButtonPressedEvent(color="blue", button="Z")
    sm.handle_questioning(event)

    assert "blue" not in sm.choices
