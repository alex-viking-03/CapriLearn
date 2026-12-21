using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Capri
{
    public class CapriGameResult
    {
        [JsonPropertyName("is_success")]
        public bool IsSuccess { get; set; }

        [JsonPropertyName("status")]
        public string Status { get; set; } = string.Empty;

        [JsonPropertyName("output")]
        public string Output { get; set; } = string.Empty;
    }
}