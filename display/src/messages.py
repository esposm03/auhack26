import asyncio
import logging

import aiomqtt

from common import (
    ButtonPressedEvent,
    ControllerCommand,
    ControllerJoinEvent,
    SliderValueEvent,
)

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
            await client.subscribe("controllers/#")
            await asyncio.gather(self.send(), self.recv())

    async def send(self):
        while True:
            msg: ControllerCommand = await self.incoming.get()
            topic = f"display/{msg.destination}"
            await self.client.publish(topic, msg.payload)

    async def recv(self):
        async for msg in self.client.messages:
            logger.debug(f"received msg: {msg}")
            handled = False
            if msg.topic.matches("controllers/+/join"):
                controller_id = msg.topic.value.split("/")[1]
                await self.outgoing.put(ControllerJoinEvent(color=controller_id))
                handled = True
            elif msg.topic.matches("controllers/+/button"):
                controller_id = msg.topic.value.split("/")[1]
                which_button = msg.payload
                await self.outgoing.put(
                    ButtonPressedEvent(
                        color=controller_id, button=which_button.decode()
                    )
                )

                await self.outgoing.put(ControllerJoinEvent(color=controller_id))
                handled = True
            elif msg.topic.matches("controllers/+/slider"):
                controller_id = msg.topic.value.split("/")[1]
                try:
                    raw_value = float(msg.payload.decode())
                except ValueError:
                    logger.warning(f"Invalid slider payload: {msg.payload!r}")
                    handled = True
                else:
                    value = max(0.0, min(100.0, raw_value))
                    await self.outgoing.put(
                        SliderValueEvent(
                            color=controller_id,
                            value=value,
                        )
                    )
                    handled = True

            if not handled:
                logger.warning(f"Unhandled MQTT msg: {msg}")
