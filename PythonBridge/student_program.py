
import json
import io
import os
from contextlib import redirect_stdout
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
STUDENT_CODE = Path(os.environ.get("CAPRI_STUDENT_CODE_PATH", BASE_DIR / "student_code.py"))

commands = []


def move(direction):
    allowed_directions = ["up", "down", "right", "left"]

    if direction not in allowed_directions:
        raise ValueError(f"Unknown direction: {direction}")

    commands.append({
        "type": "move",
        "direction": direction
    })


def collect():
    commands.append({
        "type": "collect"
    })


def main():
    student_code = STUDENT_CODE.read_text(encoding="utf-8")

    student_output = io.StringIO()

    with redirect_stdout(student_output):
        exec(
            compile(student_code, str(STUDENT_CODE), "exec"),
            {
                "move": move,
                "collect": collect
            }
        )

    result = {
        "commands": commands,
        "output": student_output.getvalue()
    }

    # В stdout выводится только JSON для PythonBridge.
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print(f"{type(ex).__name__}: {ex}", file=sys.stderr)
        sys.exit(1)
