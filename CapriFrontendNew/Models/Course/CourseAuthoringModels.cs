using System.Text.Json;
using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Course
{
    public sealed class CourseAuthoringResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;

        [JsonPropertyName("language")]
        public string Language { get; set; } = "Python";

        [JsonPropertyName("difficulty")]
        public int Difficulty { get; set; } = 1;

        [JsonPropertyName("author_id")]
        public int AuthorId { get; set; }

        [JsonPropertyName("status")]
        public string Status { get; set; } = "Draft";
    }

    public sealed class CourseAuthoringRequest
    {
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;

        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;

        [JsonPropertyName("language")]
        public string Language { get; set; } = "Python";

        [JsonPropertyName("difficulty")]
        public int Difficulty { get; set; } = 1;
    }

    public sealed class LessonAuthoringRequest
    {
        [JsonPropertyName("course_id")]
        public int CourseId { get; set; }
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;
        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;
        [JsonPropertyName("order")]
        public int Order { get; set; }
    }

    public sealed class LectureAuthoringResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }
        [JsonPropertyName("lesson_id")]
        public int LessonId { get; set; }
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;
        [JsonPropertyName("explanation")]
        public string Explanation { get; set; } = string.Empty;
        [JsonPropertyName("code_example")]
        public string? CodeExample { get; set; }
        [JsonPropertyName("order")]
        public int Order { get; set; }
    }

    public sealed class LectureAuthoringRequest
    {
        [JsonPropertyName("lesson_id")]
        public int LessonId { get; set; }
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;
        [JsonPropertyName("explanation")]
        public string Explanation { get; set; } = string.Empty;
        [JsonPropertyName("code_example")]
        public string? CodeExample { get; set; }
        [JsonPropertyName("order")]
        public int Order { get; set; }
    }

    public sealed class TaskAuthoringRequest
    {
        [JsonPropertyName("lesson_id")]
        public int LessonId { get; set; }
        [JsonPropertyName("title")]
        public string Title { get; set; } = string.Empty;
        [JsonPropertyName("description")]
        public string Description { get; set; } = string.Empty;
        [JsonPropertyName("instructions")]
        public string Instructions { get; set; } = string.Empty;
        [JsonPropertyName("starter_code")]
        public string StarterCode { get; set; } = string.Empty;
        [JsonPropertyName("order")]
        public int Order { get; set; }
        [JsonPropertyName("game_level_is_required")]
        public bool GameLevelIsRequired { get; set; }
    }

    public sealed class GameLevelAuthoringResponse
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }
        [JsonPropertyName("task_id")]
        public int TaskId { get; set; }
        [JsonPropertyName("width")]
        public int Width { get; set; }
        [JsonPropertyName("height")]
        public int Height { get; set; }
        [JsonPropertyName("entities")]
        public List<JsonElement> Entities { get; set; } = new();
        [JsonPropertyName("mechanics")]
        public JsonElement Mechanics { get; set; }
    }

    public sealed class GameLevelAuthoringRequest
    {
        [JsonPropertyName("task_id")]
        public int TaskId { get; set; }
        [JsonPropertyName("width")]
        public int Width { get; set; }
        [JsonPropertyName("height")]
        public int Height { get; set; }
        [JsonPropertyName("entities")]
        public List<Dictionary<string, object?>> Entities { get; set; } = new();
        [JsonPropertyName("mechanics")]
        public Dictionary<string, object?> Mechanics { get; set; } = new();
    }

    public sealed class ActionMessageResponse
    {
        [JsonPropertyName("message")]
        public string Message { get; set; } = string.Empty;
    }
}
