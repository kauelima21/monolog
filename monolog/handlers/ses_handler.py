import atexit
import logging

from monolog.handlers.formatter import HtmlFormatter


class SESHandler(logging.Handler):
    def __init__(
        self,
        from_email: str,
        to_emails: list[str],
        subject: str = "[{level}] {channel}",
        log_level: int = 500,
        buffer_limit: int = 1,
        region: str | None = None,
        client=None,
        bubble: bool = True,
    ) -> None:
        super().__init__()
        self.setLevel(log_level)
        self.from_email = from_email
        self.to_emails = to_emails
        self.subject_template = subject
        self.buffer_limit = buffer_limit
        self.bubble = bubble
        self.buffer: list[logging.LogRecord] = []
        self.setFormatter(HtmlFormatter())

        if client is not None:
            self._client = client
        else:
            try:
                import boto3
            except ImportError:
                raise ImportError(
                    "boto3 is required for SESHandler. "
                    "Install it with: pip install boto3"
                )
            self._client = boto3.client("ses", region_name=region)

        atexit.register(self.flush)

    def emit(self, record):
        self.buffer.append(record)
        if self.buffer_limit > 0 and len(self.buffer) >= self.buffer_limit:
            self.flush()

    def flush(self):
        if not self.buffer:
            return

        body = "<br>\n".join(self.format(record) for record in self.buffer)
        subject = self._build_subject(self.buffer[0])

        self._client.send_email(
            Source=self.from_email,
            Destination={"ToAddresses": self.to_emails},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {"Html": {"Data": body, "Charset": "UTF-8"}},
            },
        )
        self.buffer = []

    def _build_subject(self, record: logging.LogRecord) -> str:
        return self.subject_template.format(
            level=record.levelname,
            channel=record.name,
            message=record.getMessage(),
        )

    def clear(self):
        self.buffer = []

    def close(self):
        self.flush()
        atexit.unregister(self.flush)
        super().close()
