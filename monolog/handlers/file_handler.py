import logging


class FileHandler(logging.FileHandler):
    def __init__(self, path: str, log_level=100, bubble=True) -> None:
        super().__init__(path)
        self.setLevel(log_level)
        self.bubble = bubble
