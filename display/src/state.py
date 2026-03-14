import asyncio

from common import ControllerCommand, FrontendCommand


class StateMachine:
    incoming: asyncio.Queue
    to_frontend: asyncio.Queue[FrontendCommand]
    to_controllers: asyncio.Queue[ControllerCommand]

    def __init__(
        self,
        incoming: asyncio.Queue,
        to_frontend: asyncio.Queue,
        to_controllers: asyncio.Queue,
    ):
        self.incoming = incoming
        self.to_frontend = to_frontend
        self.to_controllers = to_controllers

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
        print("handling event", event)
        return [], []
