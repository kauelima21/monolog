import json

from monolog import Logger, S3Handler
from monolog.handlers.formatter import JsonFormatter


class FakeS3Client:
    def __init__(self):
        self.uploads: list[dict] = []

    def put_object(self, **kwargs):
        self.uploads.append(kwargs)


class TestS3Handler:
    def _make_handler(self, client=None, **kwargs):
        client = client or FakeS3Client()
        return S3Handler(bucket="my-bucket", client=client, **kwargs), client

    def test_buffers_records(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3")
        logger.push_handler(handler)

        logger.info("msg1")
        logger.info("msg2")
        assert len(handler.buffer) == 2
        assert len(client.uploads) == 0

    def test_flush_uploads_to_s3(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-flush")
        logger.push_handler(handler)

        logger.info("msg1")
        logger.info("msg2")
        handler.flush()

        assert len(client.uploads) == 1
        assert client.uploads[0]["Bucket"] == "my-bucket"
        assert client.uploads[0]["ContentType"] == "application/x-ndjson"
        assert len(handler.buffer) == 0

    def test_upload_content_is_ndjson(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-json")
        logger.push_handler(handler)

        logger.info("first")
        logger.warning("second")
        handler.flush()

        body = client.uploads[0]["Body"].decode("utf-8")
        lines = body.strip().split("\n")
        assert len(lines) == 2

        for line in lines:
            data = json.loads(line)
            assert "message" in data
            assert "level" in data
            assert "channel" in data

    def test_flush_on_buffer_limit(self):
        handler, client = self._make_handler(buffer_limit=3)
        logger = Logger("test-s3-limit")
        logger.push_handler(handler)

        logger.info("msg1")
        logger.info("msg2")
        assert len(client.uploads) == 0

        logger.info("msg3")
        assert len(client.uploads) == 1
        assert len(handler.buffer) == 0

    def test_no_upload_on_empty_flush(self):
        handler, client = self._make_handler()
        handler.flush()
        assert len(client.uploads) == 0

    def test_key_format(self):
        handler, client = self._make_handler(prefix="app-logs")
        logger = Logger("test-s3-key")
        logger.push_handler(handler)

        logger.info("msg")
        handler.flush()

        key = client.uploads[0]["Key"]
        assert key.startswith("app-logs/")
        assert key.endswith(".log")
        parts = key.split("/")
        assert len(parts) == 5  # prefix/YYYY/MM/DD/filename.log

    def test_prefix_strips_slashes(self):
        handler, _ = self._make_handler(prefix="/logs/app/")
        assert handler.prefix == "logs/app"

    def test_default_formatter_is_json(self):
        handler, _ = self._make_handler()
        assert isinstance(handler.formatter, JsonFormatter)

    def test_custom_formatter_preserved(self):
        from monolog.handlers.formatter import LineFormatter
        handler, _ = self._make_handler()
        custom = LineFormatter()
        handler.setFormatter(custom)

        logger = Logger("test-s3-fmt")
        logger.push_handler(handler)
        assert handler.formatter is custom

    def test_close_flushes(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-close")
        logger.push_handler(handler)

        logger.info("msg")
        handler.close()
        assert len(client.uploads) == 1

    def test_clear_without_upload(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-clear")
        logger.push_handler(handler)

        logger.info("msg")
        handler.clear()
        assert len(handler.buffer) == 0
        assert len(client.uploads) == 0

    def test_bubble_default_true(self):
        handler, _ = self._make_handler()
        assert handler.bubble is True

    def test_log_level(self):
        handler, client = self._make_handler(log_level=Logger.ERROR)
        logger = Logger("test-s3-level")
        logger.push_handler(handler)

        logger.info("should not buffer")
        logger.error("should buffer")
        assert len(handler.buffer) == 1
        assert handler.buffer[0].msg == "should buffer"

    def test_context_and_extra_in_upload(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-ctx")
        logger.push_handler(handler)

        logger.info("msg", {"user_id": 42}, extra={"pid": 1234})
        handler.flush()

        body = client.uploads[0]["Body"].decode("utf-8")
        data = json.loads(body)
        assert data["context"] == {"user_id": 42}
        assert data["extra"] == {"pid": 1234}

    def test_utf8_content(self):
        handler, client = self._make_handler()
        logger = Logger("test-s3-utf8")
        logger.push_handler(handler)

        logger.info("olá mundo", {"nome": "João"})
        handler.flush()

        body = client.uploads[0]["Body"].decode("utf-8")
        assert "olá mundo" in body
        assert "João" in body
