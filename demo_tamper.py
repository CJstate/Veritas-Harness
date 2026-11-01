"""Record a real task, alter its session log, and let Veritas catch the edit."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def veritas(*args: str) -> list[str]:
    executable = shutil.which("veritas")
    if executable:
        return [executable, *args]
    return [sys.executable, "-m", "veritas", *args]


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="veritas-tamper-") as directory:
        root = Path(directory)
        workspace = root / "workspace"
        sessions = root / "sessions"
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).parent)}
        recorded = subprocess.run(
            veritas("demo", "--dir", str(workspace), "--session-dir", str(sessions)),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if recorded.returncode:
            print(recorded.stdout, recorded.stderr)
            return recorded.returncode
        log = next(sessions.glob("*.jsonl"))
        shutil.copy2(log, log.with_suffix(".original.jsonl"))
        print("1. Recorded and verified a real tool run.")
        print("2. Changing one recorded tool result without updating its hash...")
        events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        event = next(event for event in events if event["kind"] == "tool_result")
        event["data"]["content"] = "TAMPERED: this was not the recorded tool output."
        log.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")
        print("3. Running: veritas replay <tampered-session>")
        result = subprocess.run(
            veritas("replay", str(log), "-C", str(workspace)),
            env=env,
        )
        if result.returncode != 1:
            print("Expected the tampered log to fail replay verification.", file=sys.stderr)
            return 1
        print("Demo complete: Veritas rejected the modified session log.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
