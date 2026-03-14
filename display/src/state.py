import asyncio
import logging

from common import (
    ControllerCommand,
    ControllerJoinEvent,
    FrontendCommand,
    ScoreUpdateCmd,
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
            msg = await self.incoming.get()
            fe_cmds, mqtt_cmds = self.handle(msg)

            coros = []
            for cmd in mqtt_cmds:
                coros.append(asyncio.create_task(self.to_controllers.put(cmd)))
            for cmd in fe_cmds:
                coros.append(asyncio.create_task(self.to_frontend.put(cmd)))
            if len(coros) > 0:
                await asyncio.wait(coros)

    # takes an event and returns a list of commands
    def handle(self, event) -> tuple[list[FrontendCommand], list[ControllerCommand]]:
        if isinstance(event, ControllerJoinEvent):
            logger.info(f"Controller joined: {event.color}")
            if event.color not in self.scoreboard:
                self.scoreboard[event.color] = 0
            return [
                ScoreUpdateCmd(user=event.color, score=0),
            ], []
        else:
            logger.warning(f"Unhandled event: {event}")
        return [], []

    def get_scoreboard(self) -> dict[str, int]:
        return self.scoreboard

    def get_gamestate(self) -> str:
        return self.game_state
