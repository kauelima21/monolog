import logging

from monolog import Logger, BufferHandler


class _RecordCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.setLevel(1)
        self.records: list[logging.LogRecord] = []

    def emit(self, record):
        self.records.append(record)


class TestBufferHandler:
    def test_buffers_records(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        logger = Logger("test-buf")
        logger.push_handler(buffer)

        logger.info("msg1")
        logger.info("msg2")
        assert len(capture.records) == 0
        assert len(buffer.buffer) == 2

    def test_flush_sends_to_handler(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        logger = Logger("test-flush")
        logger.push_handler(buffer)

        logger.info("msg1")
        logger.info("msg2")
        buffer.flush()
        assert len(capture.records) == 2
        assert len(buffer.buffer) == 0

    def test_flush_on_overflow(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture, buffer_limit=3, flush_on_overflow=True)
        logger = Logger("test-overflow")
        logger.push_handler(buffer)

        logger.info("msg1")
        logger.info("msg2")
        assert len(capture.records) == 0

        logger.info("msg3")  # atinge limite, flush
        assert len(capture.records) == 3
        assert len(buffer.buffer) == 0

    def test_discard_on_overflow(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture, buffer_limit=2, flush_on_overflow=False)
        logger = Logger("test-discard")
        logger.push_handler(buffer)

        logger.info("msg1")
        logger.info("msg2")  # atinge limite, descarta o mais antigo
        assert len(buffer.buffer) == 2
        assert buffer.buffer[0].msg == "msg1"

        logger.info("msg3")  # descarta msg1
        assert len(buffer.buffer) == 2
        assert buffer.buffer[0].msg == "msg2"
        assert buffer.buffer[1].msg == "msg3"

    def test_clear_without_flush(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        logger = Logger("test-clear")
        logger.push_handler(buffer)

        logger.info("msg1")
        buffer.clear()
        assert len(buffer.buffer) == 0
        assert len(capture.records) == 0

    def test_close_flushes(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        logger = Logger("test-close")
        logger.push_handler(buffer)

        logger.info("msg1")
        buffer.close()
        assert len(capture.records) == 1

    def test_inherits_handler_level(self):
        capture = _RecordCapture()
        capture.setLevel(Logger.ERROR)
        buffer = BufferHandler(capture)
        assert buffer.level == Logger.ERROR

    def test_bubble_default_true(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        assert buffer.bubble is True

    def test_bubble_false(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture, bubble=False)
        assert buffer.bubble is False

    def test_no_limit_buffers_indefinitely(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture, buffer_limit=0)
        logger = Logger("test-no-limit")
        logger.push_handler(buffer)

        for i in range(100):
            logger.info(f"msg{i}")

        assert len(buffer.buffer) == 100
        assert len(capture.records) == 0

        buffer.flush()
        assert len(capture.records) == 100

    def test_formatter_propagated_to_wrapped_handler(self):
        capture = _RecordCapture()
        buffer = BufferHandler(capture)
        logger = Logger("test-fmt-prop", timezone="UTC")
        logger.push_handler(buffer)

        logger.info("msg", {"key": "val"})
        buffer.flush()
        assert capture.records[0]._context == {"key": "val"}
