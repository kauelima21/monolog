import socket


class HostnameProcessor:
    def __init__(self):
        self._hostname = socket.gethostname()

    def __call__(self, record: dict) -> dict:
        record["extra"]["hostname"] = self._hostname
        return record
