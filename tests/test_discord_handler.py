import json

from monolog import Logger, DiscordWebhookHandler


class FakeDiscordSender:
    def __init__(self):
        self.payloads: list[dict] = []

    def __call__(self, payload):
        self.payloads.append(payload)


def _make_handler(sender=None, **kwargs):
    sender = sender or FakeDiscordSender()
    defaults = {"webhook_url": "https://discord.com/api/webhooks/fake/token"}
    defaults.update(kwargs)
    handler = DiscordWebhookHandler(**defaults)
    handler._send = sender
    return handler, sender


class TestDiscordWebhookHandler:
    def test_buffers_records(self):
        handler, sender = _make_handler(buffer_limit=5)
        logger = Logger("test-discord")
        logger.push_handler(handler)

        logger.warning("msg1")
        logger.warning("msg2")
        assert len(handler.buffer) == 2
        assert len(sender.payloads) == 0

    def test_default_sends_immediately(self):
        handler, sender = _make_handler()  # buffer_limit=1
        logger = Logger("test-discord-imm")
        logger.push_handler(handler)

        logger.warning("alert!")
        assert len(sender.payloads) == 1
        assert len(handler.buffer) == 0

    def test_flush_sends_embeds(self):
        handler, sender = _make_handler(buffer_limit=0)
        logger = Logger("test-discord-flush")
        logger.push_handler(handler)

        logger.warning("msg1")
        logger.error("msg2")
        handler.flush()

        assert len(sender.payloads) == 1
        embeds = sender.payloads[0]["embeds"]
        assert len(embeds) == 2

    def test_embed_structure(self):
        handler, sender = _make_handler()
        logger = Logger("web")
        logger.push_handler(handler)

        logger.error("Server error")

        embed = sender.payloads[0]["embeds"][0]
        assert embed["title"] == "[ERROR] web"
        assert embed["description"] == "Server error"
        assert "color" in embed
        assert "timestamp" in embed

    def test_embed_color_by_level(self):
        handler, sender = _make_handler()
        logger = Logger("test-color")
        logger.push_handler(handler)

        logger.warning("warn")
        assert sender.payloads[0]["embeds"][0]["color"] == 0xFFC107

    def test_embed_with_context(self):
        handler, sender = _make_handler()
        logger = Logger("test-ctx")
        logger.push_handler(handler)

        logger.error("fail", {"service": "redis"})

        fields = sender.payloads[0]["embeds"][0]["fields"]
        assert len(fields) >= 1
        assert fields[0]["name"] == "Context"
        assert "redis" in fields[0]["value"]

    def test_embed_with_extra(self):
        handler, sender = _make_handler()
        logger = Logger("test-extra")
        logger.push_handler(handler)

        logger.error("fail", extra={"pid": 1234})

        fields = sender.payloads[0]["embeds"][0]["fields"]
        assert any(f["name"] == "Extra" for f in fields)

    def test_embed_context_and_extra(self):
        handler, sender = _make_handler()
        logger = Logger("test-both")
        logger.push_handler(handler)

        logger.error("fail", {"uid": 1}, extra={"rid": "x"})

        fields = sender.payloads[0]["embeds"][0]["fields"]
        names = [f["name"] for f in fields]
        assert "Context" in names
        assert "Extra" in names

    def test_no_fields_when_empty(self):
        handler, sender = _make_handler()
        logger = Logger("test-no-fields")
        logger.push_handler(handler)

        logger.warning("simple msg")

        embed = sender.payloads[0]["embeds"][0]
        assert "fields" not in embed

    def test_username_in_payload(self):
        handler, sender = _make_handler(username="LogBot")
        logger = Logger("test-user")
        logger.push_handler(handler)

        logger.warning("msg")
        assert sender.payloads[0]["username"] == "LogBot"

    def test_avatar_in_payload(self):
        handler, sender = _make_handler(avatar_url="https://example.com/bot.png")
        logger = Logger("test-avatar")
        logger.push_handler(handler)

        logger.warning("msg")
        assert sender.payloads[0]["avatar_url"] == "https://example.com/bot.png"

    def test_no_username_when_not_set(self):
        handler, sender = _make_handler()
        logger = Logger("test-no-user")
        logger.push_handler(handler)

        logger.warning("msg")
        assert "username" not in sender.payloads[0]

    def test_batches_over_10_embeds(self):
        handler, sender = _make_handler(buffer_limit=0)
        logger = Logger("test-batch")
        logger.push_handler(handler)

        for i in range(15):
            logger.warning(f"msg{i}")
        handler.flush()

        assert len(sender.payloads) == 2
        assert len(sender.payloads[0]["embeds"]) == 10
        assert len(sender.payloads[1]["embeds"]) == 5

    def test_respects_log_level(self):
        handler, sender = _make_handler(log_level=Logger.ERROR)
        logger = Logger("test-level")
        logger.push_handler(handler)

        logger.warning("should not send")
        assert len(handler.buffer) == 0

        logger.error("should send")
        assert len(sender.payloads) == 1

    def test_no_send_on_empty_flush(self):
        handler, sender = _make_handler()
        handler.flush()
        assert len(sender.payloads) == 0

    def test_close_flushes(self):
        handler, sender = _make_handler(buffer_limit=0)
        logger = Logger("test-close")
        logger.push_handler(handler)

        logger.warning("msg")
        handler.close()
        assert len(sender.payloads) == 1

    def test_clear_without_sending(self):
        handler, sender = _make_handler(buffer_limit=0)
        logger = Logger("test-clear")
        logger.push_handler(handler)

        logger.warning("msg")
        handler.clear()
        assert len(handler.buffer) == 0
        assert len(sender.payloads) == 0

    def test_bubble_default_true(self):
        handler, _ = _make_handler()
        assert handler.bubble is True

    def test_default_level_is_warning(self):
        handler, _ = _make_handler()
        assert handler.level == Logger.WARNING

    def test_utf8_in_embed(self):
        handler, sender = _make_handler()
        logger = Logger("test-utf8")
        logger.push_handler(handler)

        logger.warning("Alerta crítico", {"nome": "João"})

        embed = sender.payloads[0]["embeds"][0]
        assert "Alerta crítico" in embed["description"]
        assert "João" in embed["fields"][0]["value"]
