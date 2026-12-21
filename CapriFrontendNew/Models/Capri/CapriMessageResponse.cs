using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Capri
{
    public class CapriMessageResponse
    {
        [JsonPropertyName("response")]
        public string Response { get; set; } = string.Empty;

        [JsonPropertyName("verdict")]
        public string? Verdict { get; set; }
    }
}
