import atexit
import logging
import uuid
from datetime import datetime, timezone

from monolog.handlers.formatter import JsonFormatter


class S3Handler(logging.Handler):
    def __init__(
        self,
        bucket: str,
        prefix: str = "logs",
        buffer_limit: int = 50,
        region: str | None = None,
        client=None,
        log_level: int = 100,
        bubble: bool = True,
    ) -> None:
        super().__init__()
        self.setLevel(log_level)
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.buffer_limit = buffer_limit
        self.bubble = bubble
        self.buffer: list[logging.LogRecord] = []
        self.setFormatter(JsonFormatter())

        if client is not None:
            self._client = client
        else:
            try:
                import boto3
            except ImportError:
                raise ImportError(
                    "boto3 is required for S3Handler. "
                    "Install it with: pip install boto3"
                )
            self._client = boto3.client("s3", region_name=region)

        atexit.register(self.flush)

    def emit(self, record):
        self.buffer.append(record)
        if self.buffer_limit > 0 and len(self.buffer) >= self.buffer_limit:
            self.flush()

    def flush(self):
        if not self.buffer:
            return
        content = "\n".join(self.format(record) for record in self.buffer)
        key = self._build_key()
        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content.encode("utf-8"),
            ContentType="application/x-ndjson",
        )
        self.buffer = []

    def _build_key(self) -> str:
        now = datetime.now(tz=timezone.utc)
        uid = uuid.uuid4().hex[:8]
        return f"{self.prefix}/{now:%Y/%m/%d}/{now:%H-%M-%S}_{uid}.log"

    def clear(self):
        self.buffer = []

    def close(self):
        self.flush()
        atexit.unregister(self.flush)
        super().close()
