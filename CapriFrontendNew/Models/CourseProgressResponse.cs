using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models
{
    public class CourseProgressResponse
    {
        [JsonPropertyName("course_id")]
        public int CourseId { get; set; }
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("difficulty")]
        public int Difficulty { get; set; }

        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;

        [JsonPropertyName("language")]
        public string Language { get; set; } = string.Empty;

        [JsonPropertyName("amount_of_tasks")]
        public int AmountOfTasks { get; set; }

        [JsonPropertyName("completed_tasks")]
        public int CompletedTasks { get; set; }

        [JsonPropertyName("percentage")]
        public float Percentage { get; set; }
    }
}
