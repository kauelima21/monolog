import logging
from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo

from monolog.handlers.formatter import LineFormatter


class Logger:
    EMERGENCY = 600
    ALERT = 550
    CRITICAL = 500
    ERROR = 400
    WARNING = 300
    NOTICE = 250
    INFO = 200
    DEBUG = 100

    _log_map = {
        600: "Emergency",
        550: "Alert",
        500: "Critical",
        400: "Error",
        300: "Warning",
        250: "Notice",
        200: "Info",
        100: "Debug",
    }

    _levels_registered = False

    @classmethod
    def _register_levels(cls):
        if cls._levels_registered:
            return
        for level, name in cls._log_map.items():
            logging.addLevelName(level, name.upper())
        cls._levels_registered = True

    def __init__(self, name: str, handlers: list = None, timezone: str | ZoneInfo | None = None) -> None:
        self._register_levels()
        self.channel_name = name

        if isinstance(timezone, str):
            timezone = ZoneInfo(timezone)
        self.timezone = timezone

        self._formatter = LineFormatter(tz=self.timezone)
        self._handlers: list[logging.Handler] = []
        self._processors: list[Callable[[dict], dict]] = []

        if handlers:
            for handler in handlers:
                self.push_handler(handler)

    def push_handler(self, handler: logging.Handler) -> None:
        if handler.formatter is None:
            handler.setFormatter(self._formatter)
        self._handlers.append(handler)

    def get_handlers(self) -> list[logging.Handler]:
        return self._handlers

    def push_processor(self, processor: Callable[[dict], dict]) -> None:
        self._processors.append(processor)

    def get_processors(self) -> list[Callable[[dict], dict]]:
        return self._processors

    def get_levels(self) -> list[str]:
        return list(self._log_map.values())

    def get_level_names(self, level: int) -> str:
        return self._log_map[level]

    def _log(self, level: int, message: str, context: dict = None, extra: dict = None) -> None:
        record = {
            "message": message,
            "context": context or {},
            "level": level,
            "level_name": self._log_map.get(level, "Unknown"),
            "channel": self.channel_name,
            "datetime": datetime.now(tz=self._formatter.tz),
            "extra": extra or {},
        }

        for processor in self._processors:
            record = processor(record)

        log_record = logging.LogRecord(
            name=self.channel_name,
            level=record["level"],
            pathname="",
            lineno=0,
            msg=record["message"],
            args=(),
            exc_info=None,
        )
        if record["context"]:
            log_record._context = record["context"]
        if record["extra"]:
            log_record._extra = record["extra"]

        for handler in self._handlers:
            if log_record.levelno >= handler.level:
                handler.handle(log_record)
                if not getattr(handler, "bubble", True):
                    break

    def debug(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.DEBUG, message, context, extra)

    def info(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.INFO, message, context, extra)

    def notice(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.NOTICE, message, context, extra)

    def warning(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.WARNING, message, context, extra)

    def error(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.ERROR, message, context, extra)

    def critical(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.CRITICAL, message, context, extra)

    def alert(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.ALERT, message, context, extra)

    def emergency(self, message: str, context: dict = None, extra: dict = None) -> None:
        self._log(self.EMERGENCY, message, context, extra)
