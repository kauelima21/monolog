import logging
import sys


class StreamHandler(logging.StreamHandler):
    def __init__(self, stream=sys.stdout, log_level=100, bubble=True) -> None:
        super().__init__(stream)
        self.setLevel(log_level)
        self.bubble = bubble
