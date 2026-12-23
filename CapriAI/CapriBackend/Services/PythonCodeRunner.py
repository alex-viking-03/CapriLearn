import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

@dataclass
class PythonExecutionResult:
    stdout: str
    stderr: str
    exit_code: int | None
    timed_out: bool = False
    error: str | None = None

def run_python_code(
    code: str,
    stdin_data: str = "",
    timeout_seconds: int = 30
    ) -> PythonExecutionResult:

    if not code.strip():
        return PythonExecutionResult(
            stdout="",
            stderr="",
            exit_code=None,
            error="Code is empty")

    container_name = f"Capri-run-{uuid.uuid4().hex[:12]}"

    with tempfile.TemporaryDirectory(prefix="capri_runner_") as temp_dir:
        source_path = Path(temp_dir) / "main.py"
        source_path.write_text(code, encoding="utf-8")

        command = [
            "docker", "run",
            "--rm",
            "--name", container_name,
            "-i",
            "--network", "none",
            "--memory", "128m",
            "--cpus", "0.5",
            "--pids-limit", "64",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount",
            f"type=bind,source={temp_dir},target=/app,readonly",
            "--workdir", "/app",
            "python:3.13-slim",
            "python", "-I", "-B", "/app/main.py"
            ]

        try:
            result = subprocess.run(
                command,
                input=stdin_data,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout_seconds)

            stderr = result.stderr
            error = stderr if result.returncode != 0 else None
            docker_error_text = stderr.lower()
            if any(marker in docker_error_text for marker in (
                "failed to connect to the docker api",
                "cannot connect to the docker daemon",
                "error during connect",
                "is the docker daemon running",
            )):
                return PythonExecutionResult(
                    stdout="",
                    stderr="",
                    exit_code=None,
                    error="Code execution environment is unavailable",
                )

            return PythonExecutionResult(
                stdout=result.stdout.rstrip("\n"),
                stderr=stderr,
                exit_code=result.returncode,
                error=error)

        except subprocess.TimeoutExpired:
            try:
                subprocess.run(
                    ["docker", "rm", "-f", container_name],
                    capture_output=True,
                    text=True,
                    timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass

            return PythonExecutionResult(
                stdout="",
                stderr="",
                exit_code=None,
                timed_out=True,
                error="Execution time limit exceeded")

        except FileNotFoundError:
            return PythonExecutionResult(
                stdout="",
                stderr="",
                exit_code=None,
                error="Code execution environment is unavailable")

        except OSError:
            return PythonExecutionResult(
                stdout="",
                stderr="",
                exit_code=None,
                error="Code execution environment is unavailable")
