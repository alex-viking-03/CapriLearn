import sys
import unittest
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from Services.PythonCodeRunner import run_python_code


class PythonCodeRunnerTests(unittest.TestCase):
    def test_empty_code_is_rejected_without_running_docker(self):
        with patch("Services.PythonCodeRunner.subprocess.run") as run:
            result = run_python_code("  ")
        self.assertEqual(result.error, "Code is empty")
        self.assertIsNone(result.exit_code)
        run.assert_not_called()

    def test_successful_docker_result_preserves_stdout_stderr_and_exit_code(self):
        completed = CompletedProcess(args=["docker"], returncode=0, stdout="ok\n", stderr="warning")
        with patch("Services.PythonCodeRunner.subprocess.run", return_value=completed):
            result = run_python_code("print('ok')")
        self.assertEqual((result.stdout, result.stderr, result.exit_code), ("ok", "warning", 0))
        self.assertFalse(result.timed_out)

    def test_nonzero_exit_is_returned_as_execution_error(self):
        completed = CompletedProcess(args=["docker"], returncode=1, stdout="", stderr="RuntimeError: broken")
        with patch("Services.PythonCodeRunner.subprocess.run", return_value=completed):
            result = run_python_code("raise RuntimeError('broken')")
        self.assertEqual(result.exit_code, 1)
        self.assertIn("RuntimeError", result.error)

    def test_missing_docker_is_reported_without_leaking_host_error(self):
        with patch("Services.PythonCodeRunner.subprocess.run", side_effect=FileNotFoundError("docker")):
            result = run_python_code("print('safe')")
        self.assertEqual(result.error, "Code execution environment is unavailable")
        self.assertEqual(result.stderr, "")

    def test_docker_daemon_failure_is_reported_as_unavailable(self):
        completed = CompletedProcess(args=["docker"], returncode=1, stdout="", stderr="Cannot connect to the Docker daemon")
        with patch("Services.PythonCodeRunner.subprocess.run", return_value=completed):
            result = run_python_code("print('safe')")
        self.assertEqual(result.error, "Code execution environment is unavailable")
        self.assertIsNone(result.exit_code)

    def test_timeout_attempts_container_cleanup_and_reports_timeout(self):
        with patch(
            "Services.PythonCodeRunner.subprocess.run",
            side_effect=[TimeoutExpired("docker run", 1), CompletedProcess(args=["docker", "rm"], returncode=0, stdout="", stderr="")],
        ) as run:
            result = run_python_code("while True: pass", timeout_seconds=1)
        self.assertTrue(result.timed_out)
        self.assertEqual(result.error, "Execution time limit exceeded")
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args_list[1].args[0][:2], ["docker", "rm"])

    def test_cleanup_failure_after_timeout_does_not_hide_timeout_result(self):
        with patch(
            "Services.PythonCodeRunner.subprocess.run",
            side_effect=[TimeoutExpired("docker run", 1), TimeoutExpired("docker rm", 5)],
        ):
            result = run_python_code("while True: pass", timeout_seconds=1)
        self.assertTrue(result.timed_out)

    def test_docker_command_uses_existing_isolation_flags_and_removes_temp_source(self):
        source_paths = []

        def inspect_command(command, **kwargs):
            mount = next(part for part in command if part.startswith("type=bind"))
            source_path = Path(mount.split("source=", 1)[1].split(",target=", 1)[0]) / "main.py"
            source_paths.append(source_path)
            self.assertTrue(source_path.exists())
            self.assertIn("--network", command)
            self.assertIn("none", command)
            self.assertIn("--memory", command)
            self.assertIn("--read-only", command)
            self.assertTrue(kwargs["timeout"])
            return CompletedProcess(args=command, returncode=0, stdout="ok", stderr="")

        with patch("Services.PythonCodeRunner.subprocess.run", side_effect=inspect_command):
            run_python_code("print('ok')")
        self.assertTrue(source_paths)
        self.assertFalse(source_paths[0].exists())


if __name__ == "__main__":
    unittest.main()
