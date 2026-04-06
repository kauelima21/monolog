import json
import logging
from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo


LOG_FORMAT = "[%(asctime)s] %(name)s.%(levelname)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_JSON_KWARGS = {"default": str, "ensure_ascii": False}


class LineFormatter(logging.Formatter):
    def __init__(self, tz: ZoneInfo | None = None) -> None:
        super().__init__(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)
        self.tz = tz or datetime.now(timezone.utc).astimezone().tzinfo

    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=self.tz)
        return dt.strftime(datefmt or DATE_FORMAT)

    def format(self, record):
        output = super().format(record)
        context = getattr(record, "_context", None)
        extra = getattr(record, "_extra", None)
        if context:
            output += " " + json.dumps(context, **_JSON_KWARGS)
        if extra:
            output += " " + json.dumps(extra, **_JSON_KWARGS)
        return output


class JsonFormatter(logging.Formatter):
    def __init__(self, tz: ZoneInfo | None = None) -> None:
        super().__init__()
        self.tz = tz or datetime.now(timezone.utc).astimezone().tzinfo

    def format(self, record):
        dt = datetime.fromtimestamp(record.created, tz=self.tz)
        data = {
            "message": record.getMessage(),
            "context": getattr(record, "_context", {}),
            "level": record.levelno,
            "level_name": record.levelname,
            "channel": record.name,
            "datetime": dt.strftime(DATE_FORMAT),
            "extra": getattr(record, "_extra", {}),
        }
        return json.dumps(data, **_JSON_KWARGS)


_HTML_LEVEL_COLORS = {
    "DEBUG": "#cccccc",
    "INFO": "#28a745",
    "NOTICE": "#17a2b8",
    "WARNING": "#ffc107",
    "ERROR": "#fd7e14",
    "CRITICAL": "#dc3545",
    "ALERT": "#dc3545",
    "EMERGENCY": "#721c24",
}

_HTML_TEMPLATE = """\
<table style="width:100%%;border-collapse:collapse;font-family:monospace;font-size:13px">
<tr style="background:{color};color:#fff">
  <th colspan="2" style="padding:8px;text-align:left">[{datetime}] {channel}.{level}</th>
</tr>
<tr>
  <td style="padding:6px;font-weight:bold;vertical-align:top;width:100px">Message</td>
  <td style="padding:6px">{message}</td>
</tr>
{context_row}
{extra_row}
</table>"""

_HTML_ROW = """\
<tr>
  <td style="padding:6px;font-weight:bold;vertical-align:top">{label}</td>
  <td style="padding:6px"><pre style="margin:0">{content}</pre></td>
</tr>"""


class HtmlFormatter(logging.Formatter):
    def __init__(self, tz: ZoneInfo | None = None) -> None:
        super().__init__()
        self.tz = tz or datetime.now(timezone.utc).astimezone().tzinfo

    def format(self, record):
        dt = datetime.fromtimestamp(record.created, tz=self.tz)
        context = getattr(record, "_context", None)
        extra = getattr(record, "_extra", None)

        context_row = ""
        if context:
            content = escape(json.dumps(context, indent=2, **_JSON_KWARGS))
            context_row = _HTML_ROW.format(label="Context", content=content)

        extra_row = ""
        if extra:
            content = escape(json.dumps(extra, indent=2, **_JSON_KWARGS))
            extra_row = _HTML_ROW.format(label="Extra", content=content)

        color = _HTML_LEVEL_COLORS.get(record.levelname, "#333333")

        return _HTML_TEMPLATE.format(
            color=color,
            datetime=escape(dt.strftime(DATE_FORMAT)),
            channel=escape(record.name),
            level=escape(record.levelname),
            message=escape(record.getMessage()),
            context_row=context_row,
            extra_row=extra_row,
        )


DEFAULT_FORMATTER = LineFormatter()
