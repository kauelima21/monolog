import resource
import sys


class MemoryUsageProcessor:
    def __init__(self, real_usage=True, formatted=True):
        self.real_usage = real_usage
        self.formatted = formatted
        self._is_macos = sys.platform == "darwin"

    def _get_memory_bytes(self) -> int:
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if self._is_macos:
            return usage  # macOS retorna bytes
        return usage * 1024  # Linux retorna KB

    @staticmethod
    def _format_bytes(bytes_val: int) -> str:
        if bytes_val >= 1024 * 1024 * 1024:
            return f"{bytes_val / (1024 ** 3):.2f} GB"
        if bytes_val >= 1024 * 1024:
            return f"{bytes_val / (1024 ** 2):.2f} MB"
        if bytes_val >= 1024:
            return f"{bytes_val / 1024:.2f} KB"
        return f"{bytes_val} B"

    def __call__(self, record: dict) -> dict:
        memory = self._get_memory_bytes()
        if self.formatted:
            record["extra"]["memory_usage"] = self._format_bytes(memory)
        else:
            record["extra"]["memory_usage"] = memory
        return record
