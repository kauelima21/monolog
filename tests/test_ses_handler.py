from monolog import Logger, SESHandler
from monolog.handlers.formatter import HtmlFormatter


class FakeSESClient:
    def __init__(self):
        self.emails: list[dict] = []

    def send_email(self, **kwargs):
        self.emails.append(kwargs)


class TestSESHandler:
    def _make_handler(self, client=None, **kwargs):
        client = client or FakeSESClient()
        defaults = {
            "from_email": "alerts@example.com",
            "to_emails": ["team@example.com"],
        }
        defaults.update(kwargs)
        return SESHandler(client=client, **defaults), client

    def test_buffers_records(self):
        handler, client = self._make_handler(buffer_limit=5)
        logger = Logger("test-ses")
        logger.push_handler(handler)

        logger.critical("msg1")
        logger.critical("msg2")
        assert len(handler.buffer) == 2
        assert len(client.emails) == 0

    def test_default_buffer_limit_sends_immediately(self):
        handler, client = self._make_handler()  # buffer_limit=1
        logger = Logger("test-ses-immediate")
        logger.push_handler(handler)

        logger.critical("alert!")
        assert len(client.emails) == 1
        assert len(handler.buffer) == 0

    def test_flush_sends_email(self):
        handler, client = self._make_handler(buffer_limit=0)
        logger = Logger("test-ses-flush")
        logger.push_handler(handler)

        logger.critical("msg1")
        logger.alert("msg2")
        handler.flush()

        assert len(client.emails) == 1
        email = client.emails[0]
        assert email["Source"] == "alerts@example.com"
        assert email["Destination"]["ToAddresses"] == ["team@example.com"]

    def test_email_body_is_html(self):
        handler, client = self._make_handler()
        logger = Logger("test-ses-html")
        logger.push_handler(handler)

        logger.critical("Database down", {"host": "db-01"})

        body = client.emails[0]["Message"]["Body"]["Html"]["Data"]
        assert "<table" in body
        assert "Database down" in body
        assert "db-01" in body

    def test_email_charset_utf8(self):
        handler, client = self._make_handler()
        logger = Logger("test-ses-charset")
        logger.push_handler(handler)

        logger.critical("Falha crítica", {"detalhe": "conexão"})

        email = client.emails[0]["Message"]
        assert email["Subject"]["Charset"] == "UTF-8"
        assert email["Body"]["Html"]["Charset"] == "UTF-8"
        assert "conexão" in email["Body"]["Html"]["Data"]

    def test_subject_template_default(self):
        handler, client = self._make_handler()
        logger = Logger("web")
        logger.push_handler(handler)

        logger.critical("Server down")

        subject = client.emails[0]["Message"]["Subject"]["Data"]
        assert subject == "[CRITICAL] web"

    def test_subject_template_custom(self):
        handler, client = self._make_handler(
            subject="[{level}] {channel}: {message}"
        )
        logger = Logger("api")
        logger.push_handler(handler)

        logger.alert("Disk full")

        subject = client.emails[0]["Message"]["Subject"]["Data"]
        assert subject == "[ALERT] api: Disk full"

    def test_multiple_records_in_single_email(self):
        handler, client = self._make_handler(buffer_limit=0)
        logger = Logger("test-ses-multi")
        logger.push_handler(handler)

        logger.critical("Error 1", {"code": 500})
        logger.alert("Error 2", {"code": 503})
        handler.flush()

        assert len(client.emails) == 1
        body = client.emails[0]["Message"]["Body"]["Html"]["Data"]
        assert "Error 1" in body
        assert "Error 2" in body

    def test_no_email_on_empty_flush(self):
        handler, client = self._make_handler()
        handler.flush()
        assert len(client.emails) == 0

    def test_default_formatter_is_html(self):
        handler, _ = self._make_handler()
        assert isinstance(handler.formatter, HtmlFormatter)

    def test_default_level_is_critical(self):
        handler, _ = self._make_handler()
        assert handler.level == Logger.CRITICAL

    def test_respects_log_level(self):
        handler, client = self._make_handler()
        logger = Logger("test-ses-level")
        logger.push_handler(handler)

        logger.warning("should not send")
        logger.error("should not send")
        assert len(client.emails) == 0
        assert len(handler.buffer) == 0

        logger.critical("should send")
        assert len(client.emails) == 1

    def test_multiple_recipients(self):
        handler, client = self._make_handler(
            to_emails=["a@x.com", "b@x.com", "c@x.com"]
        )
        logger = Logger("test-ses-multi-to")
        logger.push_handler(handler)

        logger.critical("alert")
        assert client.emails[0]["Destination"]["ToAddresses"] == [
            "a@x.com", "b@x.com", "c@x.com"
        ]

    def test_close_flushes(self):
        handler, client = self._make_handler(buffer_limit=0)
        logger = Logger("test-ses-close")
        logger.push_handler(handler)

        logger.critical("msg")
        handler.close()
        assert len(client.emails) == 1

    def test_clear_without_sending(self):
        handler, client = self._make_handler(buffer_limit=0)
        logger = Logger("test-ses-clear")
        logger.push_handler(handler)

        logger.critical("msg")
        handler.clear()
        assert len(handler.buffer) == 0
        assert len(client.emails) == 0

    def test_bubble_default_true(self):
        handler, _ = self._make_handler()
        assert handler.bubble is True
