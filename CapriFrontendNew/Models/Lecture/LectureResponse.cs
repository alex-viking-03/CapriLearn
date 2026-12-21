using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Lecture
{
    public class LectureResponse
    {
        [JsonPropertyName("course_id")]
        public int CourseId { get; set; }

        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("explanation")]
        public string Explanation { get; set; } = string.Empty;

        [JsonPropertyName("code_example")]
        public string? CodeExample {  get; set; }

        [JsonPropertyName("order")]
        public int Order { get; set; }
    }
}
