import uuid


class UidProcessor:
    def __init__(self, length=7):
        self._length = length
        self.reset()

    def reset(self):
        self.uid = uuid.uuid4().hex[:self._length]

    def __call__(self, record: dict) -> dict:
        record["extra"]["uid"] = self.uid
        return record
