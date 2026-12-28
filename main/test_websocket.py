import asyncio
from types import SimpleNamespace

from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase

from main.wss import SmsConsumer


class SmsConsumerTests(SimpleTestCase):
    async def test_anonymous_connection_is_rejected(self):
        communicator = WebsocketCommunicator(SmsConsumer.as_asgi(), "/ws/sms/")
        communicator.scope["user"] = AnonymousUser()

        connected, _ = await communicator.connect()

        self.assertFalse(connected)

    async def test_messages_are_isolated_by_authenticated_user(self):
        first = WebsocketCommunicator(SmsConsumer.as_asgi(), "/ws/sms/")
        second = WebsocketCommunicator(SmsConsumer.as_asgi(), "/ws/sms/")
        first.scope["user"] = SimpleNamespace(is_authenticated=True, pk=11)
        second.scope["user"] = SimpleNamespace(is_authenticated=True, pk=12)

        self.assertTrue((await first.connect())[0])
        self.assertTrue((await second.connect())[0])
        await first.send_json_to({"message": "hello"})

        self.assertEqual((await first.receive_json_from())["message"], "hello")
        with self.assertRaises(asyncio.TimeoutError):
            await asyncio.wait_for(second.receive_json_from(), timeout=0.05)

        await first.disconnect()
        await second.disconnect()

    async def test_invalid_message_is_returned_as_a_client_error(self):
        communicator = WebsocketCommunicator(SmsConsumer.as_asgi(), "/ws/sms/")
        communicator.scope["user"] = SimpleNamespace(is_authenticated=True, pk=13)
        await communicator.connect()

        await communicator.send_json_to({"message": " "})

        self.assertIn("error", await communicator.receive_json_from())
        await communicator.disconnect()
