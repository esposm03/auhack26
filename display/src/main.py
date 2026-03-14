import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

import messages
from common import ControllerCommand, FrontendCommand
from state import StateMachine

logging.basicConfig(level=logging.DEBUG)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when the server starts
    q = asyncio.Queue()

    to_controllers: asyncio.Queue[ControllerCommand] = asyncio.Queue()
    asyncio.create_task(messages.MqttHandler(q, to_controllers).run())

    to_frontend: asyncio.Queue[FrontendCommand] = asyncio.Queue()
    app.state.WS_QUEUES = {}
    asyncio.create_task(forward_websocket(to_frontend, app.state.WS_QUEUES))

    app.state.STATE_MACHINE = StateMachine(q, to_frontend, to_controllers)

    yield

    # TODO: cleanly close connection


async def forward_websocket(
    incoming: asyncio.Queue, outgoing: dict[uuid.UUID, asyncio.Queue]
):
    while True:
        msg = await incoming.get()
        asyncio.gather(*[out.put(msg) for out in outgoing.values()])


app = FastAPI(lifespan=lifespan)


@app.websocket("/ws")
async def ws(ws: WebSocket):
    await ws.accept()
    state = ws.app.state
    sm: StateMachine = state.STATE_MACHINE

    id = uuid.uuid4()
    q = asyncio.Queue()
    state.WS_QUEUES[id] = q

    try:
        await ws.send_json(
            {"kind": "scoreboard", "users": list(sm.get_scoreboard().items())}
        )
        await ws.send_json({"kind": "game_state", "state": sm.get_gamestate()})

        while True:
            msg: FrontendCommand = await q.get()
            await ws.send_text(msg.toJSON())
    except WebSocketDisconnect:
        pass
    finally:
        del state.WS_QUEUES[id]


app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")
