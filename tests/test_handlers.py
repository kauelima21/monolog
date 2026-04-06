import sys
import tempfile
import os

from monolog import Logger, StreamHandler, FileHandler


class TestStreamHandler:
    def test_default_stream_is_stdout(self):
        handler = StreamHandler()
        assert handler.stream is sys.stdout

    def test_custom_stream(self):
        handler = StreamHandler(stream=sys.stderr)
        assert handler.stream is sys.stderr

    def test_log_level_set(self):
        handler = StreamHandler(log_level=Logger.ERROR)
        assert handler.level == Logger.ERROR

    def test_default_log_level(self):
        handler = StreamHandler()
        assert handler.level == 100


class TestFileHandler:
    def test_writes_to_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
            path = f.name

        try:
            logger = Logger("file-test", timezone="UTC")
            logger.push_handler(FileHandler(path, log_level=Logger.DEBUG))
            logger.info("test file write")

            with open(path) as f:
                content = f.read()
            assert "file-test.INFO: test file write" in content
        finally:
            os.unlink(path)

    def test_log_level_set(self):
        handler = FileHandler("/dev/null", log_level=Logger.WARNING)
        assert handler.level == Logger.WARNING

    def test_respects_level_filter(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
            path = f.name

        try:
            logger = Logger("filter-test", timezone="UTC")
            logger.push_handler(FileHandler(path, log_level=Logger.WARNING))
            logger.debug("should not appear")
            logger.warning("should appear")

            with open(path) as f:
                content = f.read()
            assert "should not appear" not in content
            assert "should appear" in content
        finally:
            os.unlink(path)
