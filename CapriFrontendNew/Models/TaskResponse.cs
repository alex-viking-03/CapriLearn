using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models
{
    public class TaskResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("lecture_id")]
        public int LectureId { get; set; }

        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;

        [JsonPropertyName("instructions")]
        public string Instraсtions {  get; set; } = string.Empty;

        [JsonPropertyName("starter_code")]
        public string StarterCode {  get; set; } = string.Empty;

        [JsonPropertyName("order")]
        public int Order { get; set; }
    }
}
