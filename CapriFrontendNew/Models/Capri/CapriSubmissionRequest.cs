using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Capri
{
    public class CapriSubmissionRequest
    {
        [JsonPropertyName("task_id")]
        public int TaskId { get; set; }

        [JsonPropertyName("content")]
        public string Content { get; set; } = string.Empty;

        [JsonPropertyName("execution_result")]
        public CodeExecutionResponse? ExecutionResult { get; set; }

        [JsonPropertyName("game_result")]
        public CapriGameResult? GameResult { get; set; }
    }
}
