import os


class ProcessIdProcessor:
    def __call__(self, record: dict) -> dict:
        record["extra"]["process_id"] = os.getpid()
        return record
