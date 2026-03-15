import asyncio
import logging
import time
from dataclasses import dataclass

import common
import questions
from common import (
    ControllerCommand,
    FrontendCommand,
    PickQuestionEvent,
    PlayerMadeChoiceCmd,
    ScoreUpdateCmd,
    ShowQuestionCmd,
    ShowScoreCmd,
)

logger = logging.getLogger(__name__)


@dataclass
class MultipleChoiceQuestion:
    text: str
    choices: list[str]
    correct: int
    asked_at: float
    max_time: int


@dataclass
class SliderQuestion:
    text: str
    min_value: float
    max_value: float
    step: float
    unit: str
    correct: float
    asked_at: float
    max_time: int


class StateMachine:
    incoming: asyncio.Queue
    to_frontend: asyncio.Queue[FrontendCommand]
    to_controllers: asyncio.Queue[ControllerCommand]

    scoreboard: dict[str, int]
    game_state: str
    num_remaining_questions: int
    question: None | MultipleChoiceQuestion | SliderQuestion

    def __init__(
        self,
        incoming: asyncio.Queue,
        to_frontend: asyncio.Queue,
        to_controllers: asyncio.Queue,
    ):
        self.incoming = incoming
        self.to_frontend = to_frontend
        self.to_controllers = to_controllers

        self.scoreboard = {}
        self.game_state = "waiting"
        self.choices = {}
        self.question = None
        self.num_remaining_questions = 4

        asyncio.create_task(self.driver())

    async def driver(self):
        while True:
            try:
                msg = await self.incoming.get()
            except asyncio.QueueShutDown:
                break

            fe_cmds = []
            mqtt_cmds = []
            match self.game_state:
                case "waiting":
                    fe_cmds, mqtt_cmds = self.handle_waiting(msg)
                case "starting":
                    fe_cmds, mqtt_cmds = self.handle_starting(msg)
                case "questioning":
                    fe_cmds, mqtt_cmds = self.handle_questioning(msg)
                case "showing_score":
                    fe_cmds, mqtt_cmds = self.handle_showing_score(msg)
                case "game_finished":
                    fe_cmds, mqtt_cmds = self.handle_game_finished(msg)

            coros = []
            for cmd in mqtt_cmds:
                coros.append(asyncio.create_task(self.to_controllers.put(cmd)))
            for cmd in fe_cmds:
                coros.append(asyncio.create_task(self.to_frontend.put(cmd)))
            if len(coros) > 0:
                await asyncio.wait(coros)

    def delay(self, seconds: float, event):
        async def palle():
            await asyncio.sleep(seconds)
            await self.incoming.put(event)

        asyncio.create_task(palle())

    def pick_question(self) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        self.game_state = "questioning"
        gen_q = questions.generate_question()
        asked_at = time.time()
        if gen_q.kind == "multiple_choice":
            self.question = MultipleChoiceQuestion(
                text=gen_q.text,
                choices=gen_q.choices,
                correct=gen_q.correct,
                asked_at=asked_at,
                max_time=15,
            )
            question_payload = {
                "kind": "multiple_choice",
                "text": gen_q.text,
                "choices": gen_q.choices,
            }
        else:
            self.question = SliderQuestion(
                text=gen_q.text,
                min_value=gen_q.min_value,
                max_value=gen_q.max_value,
                step=gen_q.step,
                unit=gen_q.unit,
                correct=gen_q.correct,
                asked_at=asked_at,
                max_time=15,
            )
            question_payload = {
                "kind": "slider",
                "text": gen_q.text,
                "min": gen_q.min_value,
                "max": gen_q.max_value,
                "step": gen_q.step,
                "unit": gen_q.unit,
            }
        self.choices = {}

        total = self.question.max_time
        for i in range(total - 1):
            self.delay(total - i - 1, common.TimerEvent(remaining=i + 1, max=total))
        self.delay(total, common.TimeUpEvent())
        return [
            common.TimerCmd(remaining=total, max=total),
            ShowQuestionCmd(question=question_payload),
        ], []

    @staticmethod
    def _clamp(value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    @staticmethod
    def _slider_percent_to_value(
        percent: float, minimum: float, maximum: float
    ) -> float:
        return minimum + (percent / 100.0) * (maximum - minimum)

    @staticmethod
    def _button_to_index(raw_button: str) -> int | None:
        normalized = raw_button.strip().upper()
        direct = {
            "A": 0,
            "B": 1,
            "C": 2,
            "D": 3,
            "0": 0,
            "1": 1,
            "2": 2,
            "3": 3,
            "BUTTON_A": 0,
            "BUTTON_B": 1,
            "BUTTON_C": 2,
            "BUTTON_D": 3,
            "BTN_A": 0,
            "BTN_B": 1,
            "BTN_C": 2,
            "BTN_D": 3,
        }
        if normalized in direct:
            return direct[normalized]

        if normalized.startswith("BUTTON_") and len(normalized) > 7:
            return direct.get(normalized[-1])
        if normalized.startswith("BTN_") and len(normalized) > 4:
            return direct.get(normalized[-1])

        return None

    def handle_waiting(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ControllerJoinEvent():
                logger.info(f"Controller joined: {event.color}")
                if event.color not in self.scoreboard:
                    self.scoreboard[event.color] = 0
                return [
                    ScoreUpdateCmd(user=event.color, score=0),
                ], []
            case common.StartGameEvent():
                logger.info("Starting game")
                self.game_state = "starting"
                self.delay(5, PickQuestionEvent())
                return [], []
            case common.ButtonPressedEvent():
                return [], []
            case common.PickQuestionEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_starting(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent():
                return [], []
            case common.PickQuestionEvent():
                return self.pick_question()

            case common.StartGameEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_questioning(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent():
                if not isinstance(self.question, MultipleChoiceQuestion):
                    return [], []

                if event.color in self.choices:
                    return [], []

                answer_idx = self._button_to_index(event.button)
                if answer_idx is None or answer_idx >= len(self.question.choices):
                    logger.warning(f"Invalid button payload: {event.button!r}")
                    return [], []

                now = time.time()
                self.choices[event.color] = {
                    "answer_idx": answer_idx,
                    "when": now,
                }

                fe_cmds: list[FrontendCommand] = [
                    PlayerMadeChoiceCmd(player=event.color)
                ]

                if answer_idx == self.question.correct:
                    self.scoreboard.setdefault(event.color, 0)
                    pts = max(
                        0,
                        int(
                            10 * self.question.max_time - (now - self.question.asked_at)
                        ),
                    )
                    self.scoreboard[event.color] += pts
                    self.choices[event.color]["awarded"] = True
                    fe_cmds.append(
                        ScoreUpdateCmd(
                            user=event.color, score=self.scoreboard[event.color]
                        )
                    )

                return fe_cmds, []
            case common.SliderValueEvent():
                if not isinstance(self.question, SliderQuestion):
                    return [], []

                if event.color in self.choices:
                    return [], []

                slider_percent = self._clamp(float(event.value), 0.0, 100.0)
                slider_value = self._slider_percent_to_value(
                    slider_percent,
                    self.question.min_value,
                    self.question.max_value,
                )
                self.choices[event.color] = {
                    "slider_percent": slider_percent,
                    "slider_value": slider_value,
                    "when": time.time(),
                }
                return [PlayerMadeChoiceCmd(player=event.color)], []
            case common.TimerEvent():
                return [common.TimerCmd(remaining=event.remaining, max=event.max)], []
            case common.TimeUpEvent():
                assert self.question is not None
                for color, x in self.choices.items():
                    self.scoreboard.setdefault(color, 0)
                    if isinstance(self.question, MultipleChoiceQuestion):
                        if x.get("awarded"):
                            continue
                        if x.get("answer_idx") != self.question.correct:
                            continue

                        pts = max(
                            0,
                            int(
                                10 * self.question.max_time
                                - (x["when"] - self.question.asked_at)
                            ),
                        )
                    else:
                        span = self.question.max_value - self.question.min_value
                        if span <= 0:
                            continue

                        slider_value = x.get("slider_value")
                        if slider_value is None:
                            continue

                        normalized_error = (
                            abs(slider_value - self.question.correct) / span
                        )
                        accuracy = max(0.0, 1.0 - normalized_error)
                        pts = int(10 * self.question.max_time * accuracy)

                    self.scoreboard[color] += pts

                if isinstance(self.question, MultipleChoiceQuestion):
                    reveal_payload = {
                        "kind": "multiple_choice",
                        "correct_index": self.question.correct,
                    }
                else:
                    reveal_payload = {
                        "kind": "slider",
                        "correct_value": self.question.correct,
                    }

                self.game_state = "showing_score"
                self.delay(2, common.SendScoreboardEvent())
                return [
                    common.TimerCmd(remaining=0, max=self.question.max_time),
                    common.ScoreboardCmd(scoreboard=self.scoreboard),
                    common.RevealAnswerCmd(reveal=reveal_payload),
                ], []
            case (
                common.StartGameEvent()
                | common.PickQuestionEvent()
                | common.SendScoreboardEvent()
            ):
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_showing_score(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent():
                return [], []
            case common.SendScoreboardEvent():
                if self.num_remaining_questions > 0:
                    self.num_remaining_questions -= 1
                    self.delay(5, common.PickQuestionEvent())
                    return [
                        common.ScoreboardCmd(scoreboard=self.scoreboard),
                        ShowScoreCmd(),
                    ], []
                else:
                    winner = max(self.scoreboard.items(), key=lambda x: x[1])[0]
                    self.game_state = "game_finished"
                    self.delay(15, common.GoToWaitingEvent())
                    return [common.GameOverCmd(winner=winner)], []
            case common.PickQuestionEvent():
                return self.pick_question()
            case common.StartGameEvent() | common.TimeUpEvent():
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def handle_game_finished(
        self, event
    ) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        match event:
            case common.ButtonPressedEvent():
                return [], []
            case common.GoToWaitingEvent():
                self.game_state = "waiting"
                self.scoreboard = {player: 0 for player in self.scoreboard}
                self.num_remaining_questions = 4
                self.question = None
                self.choices = {}
                return [
                    common.SetStateWaitingCmd(),
                    common.ScoreboardCmd(scoreboard=self.scoreboard),
                ], []
            case (
                common.StartGameEvent()
                | common.PickQuestionEvent()
                | common.TimeUpEvent()
            ):
                logger.error(f"Wrong state '{self.game_state}' for event: {event}")
                return [], []
            case _:
                logger.error(f"Unhandled event: {event}")
                return [], []

    def get_scoreboard(self) -> dict[str, int]:
        return self.scoreboard

    def get_gamestate(self) -> str:
        return self.game_state
