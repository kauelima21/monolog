import atexit
import json
import logging
import urllib.request
from datetime import datetime, timezone

_LEVEL_COLORS = {
    "DEBUG": 0x95A5A6,
    "INFO": 0x28A745,
    "NOTICE": 0x17A2B8,
    "WARNING": 0xFFC107,
    "ERROR": 0xFD7E14,
    "CRITICAL": 0xDC3545,
    "ALERT": 0xDC3545,
    "EMERGENCY": 0x721C24,
}


class DiscordWebhookHandler(logging.Handler):
    def __init__(
        self,
        webhook_url: str,
        log_level: int = 300,
        buffer_limit: int = 1,
        username: str | None = None,
        avatar_url: str | None = None,
        bubble: bool = True,
    ) -> None:
        super().__init__()
        self.setLevel(log_level)
        self.webhook_url = webhook_url
        self.buffer_limit = buffer_limit
        self.username = username
        self.avatar_url = avatar_url
        self.bubble = bubble
        self.buffer: list[logging.LogRecord] = []
        self._send = self._default_send
        atexit.register(self.flush)

    def emit(self, record):
        self.buffer.append(record)
        if self.buffer_limit > 0 and len(self.buffer) >= self.buffer_limit:
            self.flush()

    def flush(self):
        if not self.buffer:
            return

        # Discord aceita até 10 embeds por mensagem
        for i in range(0, len(self.buffer), 10):
            batch = self.buffer[i : i + 10]
            embeds = [self._build_embed(record) for record in batch]
            payload = {"embeds": embeds}
            if self.username:
                payload["username"] = self.username
            if self.avatar_url:
                payload["avatar_url"] = self.avatar_url
            self._send(payload)

        self.buffer = []

    def _build_embed(self, record: logging.LogRecord) -> dict:
        context = getattr(record, "_context", None)
        extra = getattr(record, "_extra", None)
        color = _LEVEL_COLORS.get(record.levelname, 0x333333)
        dt = datetime.fromtimestamp(record.created, tz=timezone.utc)

        embed = {
            "title": f"[{record.levelname}] {record.name}",
            "description": record.getMessage(),
            "color": color,
            "timestamp": dt.isoformat(),
        }

        fields = []
        if context:
            fields.append({
                "name": "Context",
                "value": f"```json\n{json.dumps(context, default=str, ensure_ascii=False, indent=2)}\n```",
                "inline": False,
            })
        if extra:
            fields.append({
                "name": "Extra",
                "value": f"```json\n{json.dumps(extra, default=str, ensure_ascii=False, indent=2)}\n```",
                "inline": False,
            })
        if fields:
            embed["fields"] = fields

        return embed

    def _default_send(self, payload: dict):
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.webhook_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=10)

    def clear(self):
        self.buffer = []

    def close(self):
        self.flush()
        atexit.unregister(self.flush)
        super().close()
