import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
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
    app.state.to_frontend = to_frontend

    app.state.state_machine = StateMachine(q, to_frontend, to_controllers)
    yield

    # TODO: cleanly close connection


app = FastAPI(lifespan=lifespan)

app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")


@app.websocket("/ws")
async def ws(ws: WebSocket):
    await ws.accept()

    if ws.state.ws is not None:
        await ws.state.ws.send_text("disconnected")
        await ws.state.ws.close()
    ws.state.ws = ws

    ws.state.state_machine.get_state()
    # send current state to frontend

    # wait for messages from the state machine
    # TODO: if the websocket connection gets closed we should not consume messages from the to_frontend queue
    while True:
        msg: FrontendCommand = await ws.state.to_frontend.get()
        await ws.send_text(msg.payload)
