import io
import json
import sys
import unittest
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_game


LEVEL = json.dumps({"width": 2, "height": 2, "entities": []})
STUDENT_RESULT = json.dumps({"commands": [{"type": "move", "direction": "right"}], "output": "hello"})
SUCCESS_GAME = json.dumps({"isSuccess": True, "status": "Completed", "entities": [], "history": []})


class PythonBridgeTests(unittest.TestCase):
    def run_bridge(self, subprocess_results):
        stdout = io.StringIO()
        with (
            patch.object(run_game.sys, "stdin", io.StringIO(LEVEL)),
            patch.object(run_game.sys, "stdout", stdout),
            patch.object(run_game.subprocess, "run", side_effect=subprocess_results),
        ):
            try:
                run_game.main()
            except SystemExit as exit_info:
                return exit_info.code, stdout.getvalue()
        return None, stdout.getvalue()

    def test_successful_execution_emits_merged_game_and_student_output(self):
        result = CompletedProcess(["fake"], 0, SUCCESS_GAME, "")
        code, output = self.run_bridge([CompletedProcess(["python"], 0, STUDENT_RESULT, ""), result])
        self.assertIsNone(code)
        payload = json.loads(output)
        self.assertTrue(payload["isSuccess"])
        self.assertEqual(payload["output"], "hello")

    def test_student_program_error_is_reported(self):
        result = CompletedProcess(["python"], 1, "", "ValueError: bad command")
        code, _ = self.run_bridge([result])
        self.assertEqual(code, 1)

    def test_student_program_timeout_is_reported(self):
        code, output = self.run_bridge([TimeoutExpired(["python"], 5)])
        self.assertEqual(code, 1)
        self.assertIn("error", json.loads(output))

    def test_malformed_student_json_is_reported(self):
        result = CompletedProcess(["python"], 0, "{bad json", "")
        code, _ = self.run_bridge([result])
        self.assertEqual(code, 1)

    def test_game_engine_timeout_is_reported(self):
        student = CompletedProcess(["python"], 0, STUDENT_RESULT, "")
        code, _ = self.run_bridge([student, TimeoutExpired(["dotnet"], 30)])
        self.assertEqual(code, 1)

    def test_game_engine_nonzero_exit_is_reported(self):
        student = CompletedProcess(["python"], 0, STUDENT_RESULT, "")
        engine = CompletedProcess(["dotnet"], 1, "", "engine failed")
        code, _ = self.run_bridge([student, engine])
        self.assertEqual(code, 1)

    def test_game_engine_start_error_is_reported(self):
        student = CompletedProcess(["python"], 0, STUDENT_RESULT, "")
        code, _ = self.run_bridge([student, FileNotFoundError("dotnet not found")])
        self.assertEqual(code, 1)

    def test_malformed_game_engine_json_is_reported(self):
        student = CompletedProcess(["python"], 0, STUDENT_RESULT, "")
        engine = CompletedProcess(["dotnet"], 0, "{bad json", "")
        code, _ = self.run_bridge([student, engine])
        self.assertEqual(code, 1)

    def test_uncompleted_level_is_returned_as_uncompleted(self):
        game = json.dumps({"isSuccess": True, "status": "Playing", "entities": [], "history": []})
        code, output = self.run_bridge([
            CompletedProcess(["python"], 0, STUDENT_RESULT, ""),
            CompletedProcess(["dotnet"], 0, game, ""),
        ])
        self.assertIsNone(code)
        payload = json.loads(output)
        self.assertTrue(payload["isSuccess"])
        self.assertEqual(payload["status"], "Playing")


if __name__ == "__main__":
    unittest.main()
