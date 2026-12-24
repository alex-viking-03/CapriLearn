using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Capri;

public sealed class CodeExecutionResponse
{
    [JsonPropertyName("stdout")]
    public string Stdout { get; set; } = string.Empty;

    [JsonPropertyName("stderr")]
    public string Stderr { get; set; } = string.Empty;

    [JsonPropertyName("exit_code")]
    public int? ExitCode { get; set; }

    [JsonPropertyName("timed_out")]
    public bool TimedOut { get; set; }

    [JsonPropertyName("error_message")]
    public string? ErrorMessage { get; set; }
}
