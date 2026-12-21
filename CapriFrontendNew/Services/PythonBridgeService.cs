
using CapriFrontendNew.Models.GameEngine;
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

        public PythonBridgeService(string pythonPath = "python")
        {
            _pythonPath = @"C:\Users\khajj\source\repos\Capri\CapriAI\.venv\Scripts\python.exe";
            _bridgeDirectory = FindBridgeDirectory();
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
                "student_code.py"
            );

            await File.WriteAllTextAsync(
                studentCodePath,
                studentCode,
                new UTF8Encoding(false)
            );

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

            using var process = new Process
            {
                StartInfo = startInfo
            };

            process.Start();

            Task<string> outputTask =
                process.StandardOutput.ReadToEndAsync();

            Task<string> errorTask =
                process.StandardError.ReadToEndAsync();

            await process.StandardInput.WriteAsync(levelJson);
            process.StandardInput.Close();

            await process.WaitForExitAsync();

            string output = await outputTask;
            string error = await errorTask;

            // Обрабатываем ошибку GameEngine.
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

                throw new InvalidOperationException(errorMessage);
            }

            if (string.IsNullOrWhiteSpace(output))
            {
                throw new InvalidOperationException(
                    "PythonBridge вернул пустой ответ."
                );
            }

            return JsonSerializer.Deserialize<GameExecutionResponse>(
                output.Trim(),
                new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                }
            ) ?? throw new InvalidOperationException(
                "Не удалось обработать ответ GameEngine."
            );
        }
    }
}
