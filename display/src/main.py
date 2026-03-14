import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import messages
from common import ControllerCommand, FrontendCommand, StartGameEvent
from state import StateMachine

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when the server starts
    app.state.SM_QUEUE = asyncio.Queue()

    to_controllers: asyncio.Queue[ControllerCommand] = asyncio.Queue()
    asyncio.create_task(messages.MqttHandler(app.state.SM_QUEUE, to_controllers).run())

    to_frontend: asyncio.Queue[FrontendCommand] = asyncio.Queue()
    app.state.WS_QUEUES = {}
    asyncio.create_task(forward_websocket(to_frontend, app.state.WS_QUEUES))

    app.state.STATE_MACHINE = StateMachine(
        app.state.SM_QUEUE, to_frontend, to_controllers
    )

    yield

    for id, q in app.state.WS_QUEUES.items():
        q.shutdown()
    to_frontend.shutdown()
    to_controllers.shutdown()


async def forward_websocket(
    incoming: asyncio.Queue, outgoing: dict[uuid.UUID, asyncio.Queue]
):
    while True:
        try:
            msg = await incoming.get()
        except asyncio.QueueShutDown:
            break
        await asyncio.gather(*[out.put(msg) for out in outgoing.values()])


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def ws(ws: WebSocket):
    await ws.accept()
    state = ws.app.state
    sm: StateMachine = state.STATE_MACHINE

    id = uuid.uuid4()
    print("id:", id)
    q = asyncio.Queue()
    state.WS_QUEUES[id] = q

    try:
        await ws.send_json(
            {"kind": "scoreboard", "users": list(sm.get_scoreboard().items())}
        )
        await ws.send_json({"kind": "game_state", "state": sm.get_gamestate()})

        while True:
            try:
                msg: FrontendCommand = await q.get()
            except asyncio.QueueShutDown:
                break
            await ws.send_text(msg.toJSON())
    except WebSocketDisconnect:
        log.debug("websocket disconnected")
    finally:
        del state.WS_QUEUES[id]


@app.get("/start")
async def start_game(req: Request):
    print("publishing...")
    await req.app.state.SM_QUEUE.put(StartGameEvent())
    print("published...")


app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
