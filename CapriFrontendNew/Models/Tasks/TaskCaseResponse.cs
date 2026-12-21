using System.Text.Json;
using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Tasks
{
    public class TaskCaseResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("task_id")]
        public int TaskId { get; set; }

        [JsonPropertyName("input_data")]
        public JsonElement InputData { get; set; }

        [JsonPropertyName("expected_result")]
        public JsonElement ExpectedResult { get; set; }

        [JsonPropertyName("is_hidden")]
        public bool IsHidden { get; set; }
    }
}
