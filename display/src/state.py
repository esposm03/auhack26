import asyncio
import logging

from common import (
    ControllerCommand,
    ControllerJoinEvent,
    FrontendCommand,
    PickQuestionEvent,
    ScoreUpdateCmd,
    ShowQuestionCmd,
    StartGameEvent,
)

logger = logging.getLogger(__name__)


class StateMachine:
    incoming: asyncio.Queue
    to_frontend: asyncio.Queue[FrontendCommand]
    to_controllers: asyncio.Queue[ControllerCommand]

    scoreboard: dict[str, int]
    game_state: str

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

        asyncio.create_task(self.driver())

    async def driver(self):
        while True:
            try:
                msg = await self.incoming.get()
            except asyncio.QueueShutDown:
                break
            fe_cmds, mqtt_cmds = self.handle(msg)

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

    # takes an event and returns a list of commands
    def handle(self, event) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        logger.debug(f"Handling event {dir(event)}")
        if isinstance(event, ControllerJoinEvent):
            logger.info(f"Controller joined: {event.color}")
            if event.color not in self.scoreboard:
                self.scoreboard[event.color] = 0
            return [
                ScoreUpdateCmd(user=event.color, score=0),
            ], []
        elif isinstance(event, StartGameEvent) and self.game_state == "waiting":
            logger.info("Starting game")
            self.game_state = "starting"
            self.delay(5, PickQuestionEvent())
            return [], []
        elif isinstance(event, PickQuestionEvent):
            self.game_state = "questioning"
            # TODO: actually generate questions
            return [ShowQuestionCmd(question="Foo bar baz?")], []
        else:
            logger.warning(f"Unhandled event: {event}")
            return [], []

    def get_scoreboard(self) -> dict[str, int]:
        return self.scoreboard

    def get_gamestate(self) -> str:
        return self.game_state
