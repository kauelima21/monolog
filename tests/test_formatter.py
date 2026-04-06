import json
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from monolog import Logger
from monolog.handlers.formatter import LineFormatter, JsonFormatter, HtmlFormatter

Logger._register_levels()


def _make_record(name="test", level=200, msg="hello", context=None, extra=None):
    record = logging.LogRecord(
        name=name,
        level=level,
        pathname="",
        lineno=0,
        msg=msg,
        args=(),
        exc_info=None,
    )
    if context:
        record._context = context
    if extra:
        record._extra = extra
    return record


class TestLineFormatter:
    def test_format_contains_channel_and_level(self):
        formatter = LineFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record(name="app", level=200, msg="test msg"))
        assert "app.INFO" in output
        assert "test msg" in output

    def test_format_matches_pattern(self):
        formatter = LineFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record(name="web", level=300, msg="warn"))
        assert output.startswith("[")
        assert "] web.WARNING: warn" in output

    def test_context_and_extra_appended(self):
        formatter = LineFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(msg="msg", context={"uid": 1}, extra={"rid": "x"})
        output = formatter.format(record)
        assert '{"uid": 1}' in output
        assert '{"rid": "x"}' in output

    def test_timezone_utc(self):
        formatter = LineFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record())
        dt_str = output.split("]")[0][1:]
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
        now_utc = datetime.now(timezone.utc)
        assert dt.hour == now_utc.hour

    def test_timezone_offset_applied(self):
        utc_fmt = LineFormatter(tz=ZoneInfo("UTC"))
        tokyo_fmt = LineFormatter(tz=ZoneInfo("Asia/Tokyo"))
        record = _make_record()
        utc_time = utc_fmt.format(record).split("]")[0][1:]
        tokyo_time = tokyo_fmt.format(record).split("]")[0][1:]
        assert utc_time != tokyo_time

    def test_default_timezone_is_local(self):
        formatter = LineFormatter()
        assert formatter.tz is not None

    def test_utf8_output(self):
        formatter = LineFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(msg="test", context={"name": "João"})
        output = formatter.format(record)
        assert "João" in output


class TestJsonFormatter:
    def test_output_is_valid_json(self):
        formatter = JsonFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(name="app", level=200, msg="hello")
        output = formatter.format(record)
        data = json.loads(output)
        assert isinstance(data, dict)

    def test_contains_all_fields(self):
        formatter = JsonFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(name="app", level=200, msg="hello")
        data = json.loads(formatter.format(record))
        assert data["message"] == "hello"
        assert data["channel"] == "app"
        assert data["level"] == 200
        assert data["level_name"] == "INFO"
        assert "datetime" in data
        assert isinstance(data["context"], dict)
        assert isinstance(data["extra"], dict)

    def test_context_and_extra(self):
        formatter = JsonFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(context={"uid": 42}, extra={"pid": 1234})
        data = json.loads(formatter.format(record))
        assert data["context"] == {"uid": 42}
        assert data["extra"] == {"pid": 1234}

    def test_timezone_applied(self):
        utc_fmt = JsonFormatter(tz=ZoneInfo("UTC"))
        tokyo_fmt = JsonFormatter(tz=ZoneInfo("Asia/Tokyo"))
        record = _make_record()
        utc_dt = json.loads(utc_fmt.format(record))["datetime"]
        tokyo_dt = json.loads(tokyo_fmt.format(record))["datetime"]
        assert utc_dt != tokyo_dt

    def test_default_timezone_is_local(self):
        formatter = JsonFormatter()
        assert formatter.tz is not None

    def test_utf8_output(self):
        formatter = JsonFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(context={"name": "José"})
        output = formatter.format(record)
        assert "José" in output


class TestHtmlFormatter:
    def test_output_contains_html_table(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record(name="app", level=200, msg="hello"))
        assert "<table" in output
        assert "</table>" in output

    def test_contains_channel_and_level(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record(name="web", level=400, msg="fail"))
        assert "web.ERROR" in output
        assert "fail" in output

    def test_context_row(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(context={"user": "kaue"})
        output = formatter.format(record)
        assert "Context" in output
        assert "kaue" in output

    def test_extra_row(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(extra={"pid": 999})
        output = formatter.format(record)
        assert "Extra" in output
        assert "999" in output

    def test_no_context_row_when_empty(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record())
        assert "Context" not in output

    def test_no_extra_row_when_empty(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record())
        assert "Extra" not in output

    def test_html_escapes_message(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        record = _make_record(msg='<script>alert("xss")</script>')
        output = formatter.format(record)
        assert "<script>" not in output
        assert "&lt;script&gt;" in output

    def test_level_color_applied(self):
        formatter = HtmlFormatter(tz=ZoneInfo("UTC"))
        output = formatter.format(_make_record(level=400))
        assert "#fd7e14" in output  # ERROR color

    def test_default_timezone_is_local(self):
        formatter = HtmlFormatter()
        assert formatter.tz is not None
