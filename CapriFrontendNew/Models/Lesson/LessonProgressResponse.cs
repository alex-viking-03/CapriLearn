using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Lesson
{
    public class LessonProgressResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("user_id")]
        public int UserId { get; set; }

        [JsonPropertyName("lesson_id")]
        public int LessonId { get; set; }

        [JsonPropertyName("started_at")]
        public DateTime? StartedAt { get; set; }

        [JsonPropertyName("completed_at")]
        public DateTime? CompletedAt {  get; set; }

        [JsonPropertyName("is_completed")]
        public bool IsCompleted { get; set; } = false;
    }
}
