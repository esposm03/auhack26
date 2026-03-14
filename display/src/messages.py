import asyncio
import logging

import aiomqtt

from common import ControllerCommand, ControllerJoinEvent

logger = logging.getLogger(__name__)


class MqttHandler:
    client: aiomqtt.Client
    incoming: asyncio.Queue[ControllerCommand]
    outgoing: asyncio.Queue

    def __init__(
        self, outgoing: asyncio.Queue, incoming: asyncio.Queue[ControllerCommand]
    ) -> None:
        self.client = aiomqtt.Client("localhost")
        self.incoming = incoming
        self.outgoing = outgoing

    async def run(self):
        async with self.client as client:
            await client.subscribe("c2d/#")
            await asyncio.gather(self.send(), self.recv())

    async def send(self):
        while True:
            msg: ControllerCommand = await self.incoming.get()
            topic = f"d2c/{msg.destination}"
            await self.client.publish(topic, msg.payload)

    async def recv(self):
        async for msg in self.client.messages:
            logger.debug(f"received msg: {msg}")
            if msg.topic.matches("c2d/join"):
                await self.outgoing.put(ControllerJoinEvent(color=msg.payload.decode()))
            else:
                logger.warning(f"Unhandled MQTT msg: {msg}")
