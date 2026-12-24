using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Tasks
{
    public class TaskResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("lesson_id")]
        public int LessonId { get; set; }

        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;

        [JsonPropertyName("instructions")]
        public string Instructions {  get; set; } = string.Empty;

        [JsonPropertyName("starter_code")]
        public string StarterCode {  get; set; } = string.Empty;

        [JsonPropertyName("order")]
        public int Order { get; set; }

        [JsonPropertyName("game_level_is_required")]
        public bool GameLevelIsRequired { get; set; } = false;
    }
}
