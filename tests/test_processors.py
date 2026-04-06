import os
import socket

from monolog.processors import (
    MemoryUsageProcessor,
    ProcessIdProcessor,
    HostnameProcessor,
    GitProcessor,
    UidProcessor,
)


def _make_record():
    return {
        "message": "test",
        "context": {},
        "level": 200,
        "level_name": "Info",
        "channel": "test",
        "datetime": None,
        "extra": {},
    }


class TestMemoryUsageProcessor:
    def test_adds_memory_usage(self):
        record = MemoryUsageProcessor()(_make_record())
        assert "memory_usage" in record["extra"]

    def test_formatted_output(self):
        record = MemoryUsageProcessor(formatted=True)(_make_record())
        value = record["extra"]["memory_usage"]
        assert isinstance(value, str)
        assert any(unit in value for unit in ["B", "KB", "MB", "GB"])

    def test_raw_output(self):
        record = MemoryUsageProcessor(formatted=False)(_make_record())
        value = record["extra"]["memory_usage"]
        assert isinstance(value, int)
        assert value > 0


class TestProcessIdProcessor:
    def test_adds_process_id(self):
        record = ProcessIdProcessor()(_make_record())
        assert record["extra"]["process_id"] == os.getpid()

    def test_pid_is_int(self):
        record = ProcessIdProcessor()(_make_record())
        assert isinstance(record["extra"]["process_id"], int)


class TestHostnameProcessor:
    def test_adds_hostname(self):
        record = HostnameProcessor()(_make_record())
        assert record["extra"]["hostname"] == socket.gethostname()

    def test_hostname_cached(self):
        processor = HostnameProcessor()
        r1 = processor(_make_record())
        r2 = processor(_make_record())
        assert r1["extra"]["hostname"] == r2["extra"]["hostname"]


class TestGitProcessor:
    def test_returns_record(self):
        record = GitProcessor()(_make_record())
        assert "message" in record

    def test_git_is_dict_or_absent(self):
        record = GitProcessor()(_make_record())
        git = record["extra"].get("git")
        if git is not None:
            assert isinstance(git, dict)
            assert "branch" in git or "commit" in git

    def test_values_cached_on_init(self):
        processor = GitProcessor()
        r1 = processor(_make_record())
        r2 = processor(_make_record())
        assert r1["extra"].get("git") == r2["extra"].get("git")


class TestUidProcessor:
    def test_adds_uid(self):
        record = UidProcessor()(_make_record())
        assert "uid" in record["extra"]

    def test_uid_length(self):
        record = UidProcessor(length=10)(_make_record())
        assert len(record["extra"]["uid"]) == 10

    def test_uid_consistent_across_calls(self):
        processor = UidProcessor()
        r1 = processor(_make_record())
        r2 = processor(_make_record())
        assert r1["extra"]["uid"] == r2["extra"]["uid"]

    def test_reset_changes_uid(self):
        processor = UidProcessor()
        r1 = processor(_make_record())
        old_uid = r1["extra"]["uid"]
        processor.reset()
        r2 = processor(_make_record())
        assert r2["extra"]["uid"] != old_uid

    def test_default_length_is_7(self):
        record = UidProcessor()(_make_record())
        assert len(record["extra"]["uid"]) == 7
