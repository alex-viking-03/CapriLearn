using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Capri
{
    public class CapriSubmissionRequest
    {
        [JsonPropertyName("user_id")]
        public int UserId { get; set; }

        [JsonPropertyName("task_id")]
        public int TaskId { get; set; }

        [JsonPropertyName("content")]
        public string Content { get; set; } = string.Empty;

        [JsonPropertyName("game_result")]
        public CapriGameResult GameResult { get; set; } = new();
    }
}