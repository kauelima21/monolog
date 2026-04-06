import atexit
import logging


class BufferHandler(logging.Handler):
    def __init__(self, handler: logging.Handler, buffer_limit=0, flush_on_overflow=True, bubble=True) -> None:
        super().__init__()
        self.handler = handler
        self.buffer_limit = buffer_limit
        self.flush_on_overflow = flush_on_overflow
        self.bubble = bubble
        self.buffer: list[logging.LogRecord] = []
        self.setLevel(handler.level)
        atexit.register(self.flush)

    def emit(self, record):
        self.buffer.append(record)
        if self.buffer_limit > 0:
            if self.flush_on_overflow and len(self.buffer) >= self.buffer_limit:
                self.flush()
            elif not self.flush_on_overflow and len(self.buffer) > self.buffer_limit:
                self.buffer.pop(0)

    def flush(self):
        for record in self.buffer:
            self.handler.handle(record)
        self.clear()

    def clear(self):
        self.buffer = []

    def close(self):
        self.flush()
        atexit.unregister(self.flush)
        super().close()
