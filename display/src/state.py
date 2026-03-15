import asyncio
import logging
import time
from dataclasses import dataclass

import common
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


class StateMachine:
    incoming: asyncio.Queue
    to_frontend: asyncio.Queue[FrontendCommand]
    to_controllers: asyncio.Queue[ControllerCommand]

    scoreboard: dict[str, int]
    game_state: str
    num_remaining_questions: int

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
        self.question = MultipleChoiceQuestion(
            text="Foo?",
            choices=["foo", "bar", "baz", "what"],
            correct=3,
            asked_at=time.time(),
            max_time=5,
        )
        self.choices = {}

        total = self.question.max_time
        for i in range(total - 1):
            self.delay(total - i - 1, common.TimerEvent(remaining=i + 1, max=total))
        self.delay(total, common.TimeUpEvent())
        return [
            common.TimerCmd(remaining=total, max=total),
            ShowQuestionCmd(question="Foo bar baz?"),
        ], []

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
                if event.color not in self.choices:
                    # TODO: check if button is valid choice, ignore otherwise
                    self.choices[event.color] = {
                        "btn": event.button,
                        "when": time.time(),
                    }
                return [PlayerMadeChoiceCmd(player=event.color)], []
            case common.TimerEvent():
                return [common.TimerCmd(remaining=event.remaining, max=event.max)], []
            case common.TimeUpEvent():
                assert self.question is not None
                for color, x in self.choices.items():
                    pts = 10 * self.question.max_time - (
                        x["when"] - self.question.asked_at
                    )
                    self.scoreboard[color] += pts
                    # TODO: do something with the points
                self.game_state = "showing_score"
                self.delay(1, common.SendScoreboardEvent())
                return [ShowScoreCmd()], []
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
                    return [ShowScoreCmd()], []
                else:
                    winner = max(self.scoreboard.items(), key=lambda x: x[1])[0]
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
                return [], []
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
