
using CapriFrontendNew.Models.GameEngine;
using CapriFrontendNew.Models.Capri;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;

namespace CapriFrontendNew.Services
{
    public class PythonBridgeService
    {
        private readonly string _bridgeDirectory;
        private readonly string _pythonPath;

        private readonly JsonSerializerOptions _jsonOptions = new()
        {
            PropertyNamingPolicy = JsonNamingPolicy.CamelCase
        };

        public PythonBridgeService(string? pythonPath = null)
        {
            _bridgeDirectory = FindBridgeDirectory();
            _pythonPath = pythonPath ?? FindProjectPythonPath() ?? "python";
        }

        private string? FindProjectPythonPath()
        {
            DirectoryInfo? root = Directory.GetParent(_bridgeDirectory);
            if (root == null)
                return null;

            string relativePath = OperatingSystem.IsWindows()
                ? Path.Combine("CapriAI", ".venv", "Scripts", "python.exe")
                : Path.Combine("CapriAI", ".venv", "bin", "python");
            string candidate = Path.Combine(root.FullName, relativePath);
            return File.Exists(candidate) ? candidate : null;
        }

        private static string FindBridgeDirectory()
        {
            DirectoryInfo? directory =
                new DirectoryInfo(AppContext.BaseDirectory);

            while (directory != null)
            {
                string bridgePath = Path.Combine(
                    directory.FullName,
                    "PythonBridge"
                );

                if (File.Exists(Path.Combine(bridgePath, "run_game.py")))
                    return bridgePath;

                directory = directory.Parent;
            }

            throw new DirectoryNotFoundException(
                "Не удалось найти папку PythonBridge."
            );
        }

        public async Task<GameExecutionResponse> ExecuteAsync(
            string studentCode,
            GameLevelResponse level)
        {
            string studentCodePath = Path.Combine(
                _bridgeDirectory,
                $"student_code_{Guid.NewGuid():N}.py"
            );

            await File.WriteAllTextAsync(studentCodePath, studentCode, new UTF8Encoding(false));

            string levelJson = JsonSerializer.Serialize(
                level,
                _jsonOptions
            );

            var startInfo = new ProcessStartInfo
            {
                FileName = _pythonPath,
                Arguments = "run_game.py",
                WorkingDirectory = _bridgeDirectory,
                RedirectStandardInput = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
                StandardErrorEncoding = Encoding.UTF8,
                UseShellExecute = false,
                CreateNoWindow = true
            };

            startInfo.Environment["PYTHONIOENCODING"] = "utf-8";
            startInfo.Environment["CAPRI_STUDENT_CODE_PATH"] = studentCodePath;

            using var process = new Process
            {
                StartInfo = startInfo
            };

            try
            {
                process.Start();

                Task<string> outputTask = process.StandardOutput.ReadToEndAsync();
                Task<string> errorTask = process.StandardError.ReadToEndAsync();

                await process.StandardInput.WriteAsync(levelJson);
                process.StandardInput.Close();

                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(45));
                try
                {
                    await process.WaitForExitAsync(timeout.Token);
                }
                catch (OperationCanceledException)
                {
                    if (!process.HasExited)
                        process.Kill(entireProcessTree: true);
                    await process.WaitForExitAsync();
                    _ = await outputTask;

                    return new GameExecutionResponse
                    {
                        IsSuccess = false,
                        Status = "ExecutionError",
                        Error = "Превышено время выполнения программы.",
                        Stderr = await errorTask
                    };
                }

                string output = await outputTask;
                string error = await errorTask;

                // Обрабатываем ошибку PythonBridge или GameEngine.
                if (process.ExitCode != 0)
                {
                    string errorMessage = "Не удалось выполнить программу.";

                    try
                    {
                        using JsonDocument document = JsonDocument.Parse(output.Trim());

                        if (document.RootElement.TryGetProperty(
                            "error", out JsonElement errorElement))
                        {
                            errorMessage = errorElement.GetString()
                                ?? errorMessage;
                        }
                    }
                    catch (JsonException)
                    {
                        if (!string.IsNullOrWhiteSpace(error))
                            errorMessage = error;
                    }

                    return new GameExecutionResponse
                    {
                        IsSuccess = false,
                        Status = "ExecutionError",
                        Error = errorMessage,
                        Stderr = error
                    };
                }

                if (string.IsNullOrWhiteSpace(output))
                    throw new InvalidOperationException("PythonBridge вернул пустой ответ.");

                return JsonSerializer.Deserialize<GameExecutionResponse>(
                    output.Trim(),
                    new JsonSerializerOptions
                    {
                        PropertyNameCaseInsensitive = true
                    }
                ) ?? throw new InvalidOperationException("Не удалось обработать ответ GameEngine.");
            }
            finally
            {
                try
                {
                    if (!process.HasExited)
                        process.Kill(entireProcessTree: true);
                }
                catch (InvalidOperationException)
                {
                    // The process may not have started.
                }
                catch (System.ComponentModel.Win32Exception)
                {
                    // The process may have exited while cleanup was starting.
                }

                try
                {
                    if (File.Exists(studentCodePath))
                        File.Delete(studentCodePath);
                }
                catch (IOException)
                {
                    // Cleanup failure must not hide the execution result.
                }
                catch (UnauthorizedAccessException)
                {
                    // Cleanup failure must not hide the execution result.
                }
            }
        }

        public async Task<CodeExecutionResponse> ExecuteCodeAsync(string studentCode)
        {
            string studentCodePath = Path.Combine(
                _bridgeDirectory,
                $"student_code_{Guid.NewGuid():N}.py");
            Process? process = null;

            try
            {
                await File.WriteAllTextAsync(studentCodePath, studentCode, new UTF8Encoding(false));
                var startInfo = new ProcessStartInfo
                {
                    FileName = _pythonPath,
                    WorkingDirectory = _bridgeDirectory,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    StandardOutputEncoding = Encoding.UTF8,
                    StandardErrorEncoding = Encoding.UTF8,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                startInfo.ArgumentList.Add(studentCodePath);
                startInfo.Environment["PYTHONIOENCODING"] = "utf-8";

                process = new Process { StartInfo = startInfo };
                process.Start();
                Task<string> stdoutTask = process.StandardOutput.ReadToEndAsync();
                Task<string> stderrTask = process.StandardError.ReadToEndAsync();

                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
                try
                {
                    await process.WaitForExitAsync(timeout.Token);
                }
                catch (OperationCanceledException)
                {
                    if (!process.HasExited)
                        process.Kill(entireProcessTree: true);
                    await process.WaitForExitAsync();
                    return new CodeExecutionResponse
                    {
                        Stdout = await stdoutTask,
                        Stderr = await stderrTask,
                        TimedOut = true,
                        ErrorMessage = "Превышено время выполнения программы."
                    };
                }

                return new CodeExecutionResponse
                {
                    Stdout = await stdoutTask,
                    Stderr = await stderrTask,
                    ExitCode = process.ExitCode
                };
            }
            catch (Exception ex)
            {
                return new CodeExecutionResponse
                {
                    Stderr = ex.Message,
                    ErrorMessage = "Не удалось запустить Python-программу."
                };
            }
            finally
            {
                try
                {
                    if (process is { HasExited: false })
                        process.Kill(entireProcessTree: true);
                }
                catch (InvalidOperationException)
                {
                    // The process may have exited while cleanup was starting.
                }
                catch (System.ComponentModel.Win32Exception)
                {
                    // Preserve the execution result if the process cannot be killed.
                }
                finally
                {
                    process?.Dispose();
                }

                try
                {
                    if (File.Exists(studentCodePath))
                        File.Delete(studentCodePath);
                }
                catch (IOException)
                {
                    // Cleanup failure must not hide the execution result.
                }
                catch (UnauthorizedAccessException)
                {
                    // Cleanup failure must not hide the execution result.
                }
            }
        }
    }
}
