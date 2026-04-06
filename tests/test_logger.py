import logging
from zoneinfo import ZoneInfo

import pytest

from monolog import Logger, StreamHandler, FileHandler
from monolog.handlers.formatter import LineFormatter


class TestLoggerInit:
    def test_creates_with_name(self):
        logger = Logger("test")
        assert logger.channel_name == "test"

    def test_creates_with_handlers(self):
        handler = StreamHandler(log_level=Logger.DEBUG)
        logger = Logger("test", handlers=[handler])
        assert handler in logger.get_handlers()

    def test_creates_without_handlers(self):
        logger = Logger("test-empty")
        assert logger.get_handlers() == []

    def test_timezone_none_uses_local(self):
        logger = Logger("test-tz-none")
        assert logger.timezone is None
        assert logger._formatter.tz is not None

    def test_timezone_from_string(self):
        logger = Logger("test-tz-str", timezone="UTC")
        assert logger.timezone == ZoneInfo("UTC")

    def test_timezone_from_zoneinfo(self):
        tz = ZoneInfo("America/Sao_Paulo")
        logger = Logger("test-tz-zi", timezone=tz)
        assert logger.timezone is tz

    def test_invalid_timezone_raises(self):
        with pytest.raises(Exception):
            Logger("test-bad-tz", timezone="Invalid/Timezone")


class TestLoggerHandlers:
    def test_push_handler(self):
        logger = Logger("test-push")
        handler = StreamHandler(log_level=Logger.DEBUG)
        logger.push_handler(handler)
        assert handler in logger.get_handlers()

    def test_push_handler_sets_formatter(self):
        logger = Logger("test-fmt", timezone="UTC")
        handler = StreamHandler(log_level=Logger.DEBUG)
        logger.push_handler(handler)
        assert isinstance(handler.formatter, LineFormatter)
        assert handler.formatter.tz == ZoneInfo("UTC")

    def test_multiple_handlers(self):
        logger = Logger("test-multi")
        h1 = StreamHandler(log_level=Logger.DEBUG)
        h2 = StreamHandler(log_level=Logger.ERROR)
        logger.push_handler(h1)
        logger.push_handler(h2)
        assert len(logger.get_handlers()) == 2

    def test_push_handler_respects_existing_formatter(self):
        logger = Logger("test-keep-fmt", timezone="UTC")
        custom_fmt = logging.Formatter("CUSTOM: %(message)s")
        handler = StreamHandler(log_level=Logger.DEBUG)
        handler.setFormatter(custom_fmt)
        logger.push_handler(handler)
        assert handler.formatter is custom_fmt

    def test_push_handler_sets_formatter_when_none(self):
        logger = Logger("test-set-fmt", timezone="UTC")
        handler = StreamHandler(log_level=Logger.DEBUG)
        assert handler.formatter is None
        logger.push_handler(handler)
        assert isinstance(handler.formatter, LineFormatter)


class TestLoggerLevels:
    def test_get_levels(self):
        logger = Logger("test-levels")
        levels = logger.get_levels()
        assert levels == ["Emergency", "Alert", "Critical", "Error", "Warning", "Notice", "Info", "Debug"]

    def test_get_level_names(self):
        logger = Logger("test-names")
        assert logger.get_level_names(Logger.DEBUG) == "Debug"
        assert logger.get_level_names(Logger.INFO) == "Info"
        assert logger.get_level_names(Logger.NOTICE) == "Notice"
        assert logger.get_level_names(Logger.WARNING) == "Warning"
        assert logger.get_level_names(Logger.ERROR) == "Error"
        assert logger.get_level_names(Logger.CRITICAL) == "Critical"
        assert logger.get_level_names(Logger.ALERT) == "Alert"
        assert logger.get_level_names(Logger.EMERGENCY) == "Emergency"

    def test_get_level_names_invalid_raises(self):
        logger = Logger("test-invalid")
        with pytest.raises(KeyError):
            logger.get_level_names(999)

    def test_custom_levels_registered(self):
        Logger._levels_registered = False
        Logger._register_levels()
        assert logging.getLevelName(Logger.NOTICE) == "NOTICE"
        assert logging.getLevelName(Logger.ALERT) == "ALERT"
        assert logging.getLevelName(Logger.EMERGENCY) == "EMERGENCY"


class _RecordCapture(logging.Handler):
    """Handler que captura records para testes."""

    def __init__(self):
        super().__init__()
        self.setLevel(1)
        self.records: list[logging.LogRecord] = []

    def emit(self, record):
        self.records.append(record)


class TestLoggerLogMethods:
    @pytest.fixture()
    def logger_with_handler(self):
        capture = _RecordCapture()
        logger = Logger("test-log")
        logger.push_handler(capture)
        return logger, capture

    def test_debug(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.debug("test message")
        assert len(capture.records) == 1
        assert capture.records[0].levelno == Logger.DEBUG
        assert capture.records[0].msg == "test message"

    def test_info(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.info("test message")
        assert capture.records[0].levelno == Logger.INFO

    def test_notice(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.notice("test message")
        assert capture.records[0].levelno == Logger.NOTICE

    def test_warning(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.warning("test message")
        assert capture.records[0].levelno == Logger.WARNING

    def test_error(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.error("test message")
        assert capture.records[0].levelno == Logger.ERROR

    def test_critical(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.critical("test message")
        assert capture.records[0].levelno == Logger.CRITICAL

    def test_alert(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.alert("test message")
        assert capture.records[0].levelno == Logger.ALERT

    def test_emergency(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.emergency("test message")
        assert capture.records[0].levelno == Logger.EMERGENCY

    def test_handler_level_filters(self):
        capture = _RecordCapture()
        capture.setLevel(Logger.WARNING)
        logger = Logger("test-filter")
        logger.push_handler(capture)

        logger.debug("should not appear")
        logger.info("should not appear")
        logger.warning("should appear")
        assert len(capture.records) == 1
        assert capture.records[0].levelno == Logger.WARNING


class TestLoggerContext:
    @pytest.fixture()
    def logger_with_handler(self):
        capture = _RecordCapture()
        logger = Logger("test-ctx")
        logger.push_handler(capture)
        return logger, capture

    def test_context_attached_to_record(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.info("msg", {"user_id": 42})
        assert capture.records[0]._context == {"user_id": 42}

    def test_no_context_has_no_attribute(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.info("msg")
        assert not hasattr(capture.records[0], "_context")

    def test_extra_attached_to_record(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.info("msg", extra={"memory": "2MB"})
        assert capture.records[0]._extra == {"memory": "2MB"}

    def test_context_and_extra_together(self, logger_with_handler):
        logger, capture = logger_with_handler
        logger.info("msg", {"user_id": 1}, extra={"request_id": "abc"})
        record = capture.records[0]
        assert record._context == {"user_id": 1}
        assert record._extra == {"request_id": "abc"}

    def test_context_appears_in_formatted_output(self):
        formatter = LineFormatter()
        capture = _RecordCapture()
        capture.setFormatter(formatter)
        logger = Logger("test-fmt-ctx")
        logger.push_handler(capture)

        logger.info("User login", {"user_id": 42})
        output = formatter.format(capture.records[0])
        assert '"user_id": 42' in output
        assert "User login" in output

    def test_extra_appears_in_formatted_output(self):
        formatter = LineFormatter()
        capture = _RecordCapture()
        capture.setFormatter(formatter)
        logger = Logger("test-fmt-extra")
        logger.push_handler(capture)

        logger.info("msg", extra={"mem": "2MB"})
        output = formatter.format(capture.records[0])
        assert '"mem": "2MB"' in output

    def test_context_and_extra_both_in_output(self):
        formatter = LineFormatter()
        capture = _RecordCapture()
        capture.setFormatter(formatter)
        logger = Logger("test-fmt-both")
        logger.push_handler(capture)

        logger.info("msg", {"uid": 1}, extra={"rid": "x"})
        output = formatter.format(capture.records[0])
        assert '"uid": 1' in output
        assert '"rid": "x"' in output
        # context vem antes de extra
        ctx_pos = output.index('"uid"')
        extra_pos = output.index('"rid"')
        assert ctx_pos < extra_pos


class TestLoggerProcessors:
    @pytest.fixture()
    def logger_with_handler(self):
        capture = _RecordCapture()
        logger = Logger("test-proc")
        logger.push_handler(capture)
        return logger, capture

    def test_push_processor(self):
        logger = Logger("test-push-proc")
        processor = lambda record: record
        logger.push_processor(processor)
        assert processor in logger.get_processors()

    def test_processor_receives_record_dict(self, logger_with_handler):
        logger, capture = logger_with_handler
        received = {}

        def spy(record):
            received.update(record)
            return record

        logger.push_processor(spy)
        logger.info("hello", {"uid": 1})

        assert received["message"] == "hello"
        assert received["context"] == {"uid": 1}
        assert received["level"] == Logger.INFO
        assert received["level_name"] == "Info"
        assert received["channel"] == "test-proc"
        assert "datetime" in received
        assert isinstance(received["extra"], dict)

    def test_processor_enriches_extra(self, logger_with_handler):
        logger, capture = logger_with_handler

        def add_request_id(record):
            record["extra"]["request_id"] = "abc-123"
            return record

        logger.push_processor(add_request_id)
        logger.info("msg")
        assert capture.records[0]._extra == {"request_id": "abc-123"}

    def test_processor_modifies_message(self, logger_with_handler):
        logger, capture = logger_with_handler

        def uppercase(record):
            record["message"] = record["message"].upper()
            return record

        logger.push_processor(uppercase)
        logger.info("hello world")
        assert capture.records[0].msg == "HELLO WORLD"

    def test_processor_modifies_context(self, logger_with_handler):
        logger, capture = logger_with_handler

        def sanitize(record):
            if "password" in record["context"]:
                record["context"]["password"] = "***"
            return record

        logger.push_processor(sanitize)
        logger.info("login", {"user": "kaue", "password": "secret"})
        assert capture.records[0]._context["password"] == "***"

    def test_multiple_processors_run_in_order(self, logger_with_handler):
        logger, capture = logger_with_handler
        order = []

        def first(record):
            order.append("first")
            record["extra"]["step"] = 1
            return record

        def second(record):
            order.append("second")
            record["extra"]["step"] = 2
            return record

        logger.push_processor(first)
        logger.push_processor(second)
        logger.info("msg")

        assert order == ["first", "second"]
        assert capture.records[0]._extra["step"] == 2

    def test_processor_preserves_caller_extra(self, logger_with_handler):
        logger, capture = logger_with_handler

        def add_pid(record):
            record["extra"]["pid"] = 1234
            return record

        logger.push_processor(add_pid)
        logger.info("msg", extra={"caller_key": "val"})

        extra = capture.records[0]._extra
        assert extra["caller_key"] == "val"
        assert extra["pid"] == 1234

    def test_processor_output_in_formatted_log(self):
        capture = _RecordCapture()
        logger = Logger("test-proc-fmt")
        logger.push_handler(capture)

        def add_version(record):
            record["extra"]["app_version"] = "1.0.0"
            return record

        logger.push_processor(add_version)
        logger.info("deploy")

        output = logger._formatter.format(capture.records[0])
        assert '"app_version": "1.0.0"' in output


class TestLoggerBubble:
    def test_bubble_true_continues_to_next_handler(self):
        c1 = _RecordCapture()
        c1.bubble = True
        c2 = _RecordCapture()
        logger = Logger("test-bubble-true")
        logger.push_handler(c1)
        logger.push_handler(c2)

        logger.info("msg")
        assert len(c1.records) == 1
        assert len(c2.records) == 1

    def test_bubble_false_stops_propagation(self):
        c1 = _RecordCapture()
        c1.bubble = False
        c2 = _RecordCapture()
        logger = Logger("test-bubble-false")
        logger.push_handler(c1)
        logger.push_handler(c2)

        logger.info("msg")
        assert len(c1.records) == 1
        assert len(c2.records) == 0

    def test_bubble_default_is_true(self):
        handler = StreamHandler(log_level=Logger.DEBUG)
        assert handler.bubble is True

    def test_bubble_false_on_stream_handler(self):
        handler = StreamHandler(log_level=Logger.DEBUG, bubble=False)
        assert handler.bubble is False

    def test_bubble_false_on_file_handler(self):
        handler = FileHandler("/dev/null", log_level=Logger.DEBUG, bubble=False)
        assert handler.bubble is False

    def test_bubble_stops_at_correct_handler(self):
        c1 = _RecordCapture()
        c1.bubble = True
        c2 = _RecordCapture()
        c2.bubble = False
        c3 = _RecordCapture()
        logger = Logger("test-bubble-mid")
        logger.push_handler(c1)
        logger.push_handler(c2)
        logger.push_handler(c3)

        logger.info("msg")
        assert len(c1.records) == 1
        assert len(c2.records) == 1
        assert len(c3.records) == 0

    def test_bubble_only_affects_matching_handlers(self):
        c1 = _RecordCapture()
        c1.setLevel(Logger.DEBUG)
        c1.bubble = False
        c2 = _RecordCapture()
        c2.setLevel(Logger.ERROR)
        logger = Logger("test-bubble-level")
        logger.push_handler(c1)
        logger.push_handler(c2)

        # DEBUG: c1 handles and stops (bubble=False), c2 wouldn't match anyway
        logger.debug("msg")
        assert len(c1.records) == 1
        assert len(c2.records) == 0

    def test_bubble_false_handler_skipped_by_level_doesnt_stop(self):
        c1 = _RecordCapture()
        c1.setLevel(Logger.ERROR)
        c1.bubble = False
        c2 = _RecordCapture()
        c2.setLevel(Logger.DEBUG)
        logger = Logger("test-bubble-skip")
        logger.push_handler(c1)
        logger.push_handler(c2)

        # DEBUG: c1 doesn't match (level too low), c2 matches
        logger.debug("msg")
        assert len(c1.records) == 0
        assert len(c2.records) == 1
