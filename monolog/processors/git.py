import subprocess


class GitProcessor:
    def __init__(self):
        self._branch = self._run("git rev-parse --abbrev-ref HEAD")
        self._commit = self._run("git rev-parse --short HEAD")

    @staticmethod
    def _run(cmd: str) -> str | None:
        try:
            result = subprocess.run(
                cmd.split(),
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        return None

    def __call__(self, record: dict) -> dict:
        git = {}
        if self._branch:
            git["branch"] = self._branch
        if self._commit:
            git["commit"] = self._commit
        if git:
            record["extra"]["git"] = git
        return record
