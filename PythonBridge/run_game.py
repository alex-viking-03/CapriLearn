
import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STUDENT_PROGRAM = BASE_DIR / "student_program.py"
ENGINE_PROJECT = BASE_DIR.parent / "CapriGameEngine"


def main():
    level_json = sys.stdin.read()

    if not level_json.strip():
        print("Game level configuration was not received.", file=sys.stderr)
        sys.exit(1)

    try:
        level = json.loads(level_json)

        if not isinstance(level, dict):
            raise ValueError("Level configuration must be a JSON object.")

        if not isinstance(level.get("entities"), list):
            raise ValueError("Level entities must be an array.")

        if not isinstance(level.get("width"), int) or not isinstance(level.get("height"), int):
            raise ValueError("Level width and height must be integers.")

    except (json.JSONDecodeError, ValueError) as ex:
        print(f"Invalid level configuration: {ex}", file=sys.stderr)
        sys.exit(1)

    # Выполняем программу ученика.
    try:
        student_result = subprocess.run(
            [sys.executable, str(STUDENT_PROGRAM)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5
        )
    except subprocess.TimeoutExpired:
        print(json.dumps({"error": "Программа выполнялась слишком долго. Проверь, нет ли бесконечного цикла."}))
        sys.exit(1)
    except OSError as ex:
        print(f"Не удалось запустить Python-процесс: {ex}", file=sys.stderr)
        sys.exit(1)

    if student_result.returncode != 0:
        print(student_result.stderr, file=sys.stderr)
        sys.exit(1)

    try:
        student_data = json.loads(student_result.stdout)

        commands = student_data["commands"]
        student_output = student_data["output"]

        if not isinstance(commands, list):
            raise ValueError("Student commands must be a JSON array.")

        if not isinstance(student_output, str):
            raise ValueError("Student output must be a string.")

    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as ex:
        print(f"Invalid student program response: {ex}", file=sys.stderr)
        sys.exit(1)

    # Передаём GameEngine только игровые команды.
    game_data = {
        "level": level,
        "commands": commands
    }

    engine_command = [
        "dotnet",
        "run",
        "--project",
        str(ENGINE_PROJECT)
    ]

    try:
        engine_result = subprocess.run(
            engine_command,
            input=json.dumps(game_data),
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ENGINE_PROJECT,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        print("GameEngine превысил время выполнения.", file=sys.stderr)
        sys.exit(1)
    except OSError as ex:
        print(f"Не удалось запустить GameEngine: {ex}", file=sys.stderr)
        sys.exit(1)

    if engine_result.returncode != 0:
        print(engine_result.stderr, file=sys.stderr)

        if engine_result.stdout.strip():
            print(engine_result.stdout.strip().splitlines()[-1])

        sys.exit(1)

    output_lines = engine_result.stdout.strip().splitlines()

    if not output_lines:
        print("GameEngine returned an empty response.", file=sys.stderr)
        sys.exit(1)

    response_json = output_lines[-1]

    try:
        game_response = json.loads(response_json)
    except json.JSONDecodeError as ex:
        print(f"Invalid GameEngine response: {ex}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(game_response, dict):
        print("GameEngine response must be a JSON object.", file=sys.stderr)
        sys.exit(1)
    if not isinstance(game_response.get("isSuccess"), bool):
        print("GameEngine response has no valid isSuccess field.", file=sys.stderr)
        sys.exit(1)
    if game_response.get("status") not in {"Playing", "Completed"}:
        print("GameEngine response has no valid status field.", file=sys.stderr)
        sys.exit(1)

    # Объединяем игровой результат и вывод ученика.
    game_response["output"] = student_output

    print(json.dumps(game_response, ensure_ascii=False))


if __name__ == "__main__":
    main()
