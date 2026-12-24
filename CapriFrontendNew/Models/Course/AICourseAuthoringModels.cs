using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.Course;

public sealed class GenerateCourseDraftRequest
{
    [JsonPropertyName("request")] public string Request { get; set; } = string.Empty;
    [JsonPropertyName("language")] public string Language { get; set; } = "Python";
    [JsonPropertyName("difficulty")] public int Difficulty { get; set; } = 1;
    [JsonPropertyName("target_audience")] public string TargetAudience { get; set; } = "Начинающие";
    [JsonPropertyName("lesson_count")] public int LessonCount { get; set; } = 6;
    [JsonPropertyName("additional_requirements")] public string AdditionalRequirements { get; set; } = string.Empty;
}

public sealed class ReviseCourseDraftRequest
{
    [JsonPropertyName("course")] public GeneratedCourse Course { get; set; } = new();
    [JsonPropertyName("request")] public string Request { get; set; } = string.Empty;
    [JsonPropertyName("target_audience")] public string TargetAudience { get; set; } = "Начинающие";
}

public sealed class CourseDraftResult
{
    [JsonPropertyName("status")] public string Status { get; set; } = string.Empty;
    [JsonPropertyName("message")] public string Message { get; set; } = string.Empty;
    [JsonPropertyName("course")] public GeneratedCourse? Course { get; set; }
}

public sealed class GeneratedCourse
{
    [JsonPropertyName("title")] public string Title { get; set; } = string.Empty;
    [JsonPropertyName("description")] public string Description { get; set; } = string.Empty;
    [JsonPropertyName("language")] public string Language { get; set; } = "Python";
    [JsonPropertyName("difficulty")] public int Difficulty { get; set; } = 1;
    [JsonPropertyName("lessons")] public List<GeneratedLesson> Lessons { get; set; } = new();
}

public sealed class GeneratedLesson
{
    [JsonPropertyName("title")] public string Title { get; set; } = string.Empty;
    [JsonPropertyName("description")] public string Description { get; set; } = string.Empty;
    [JsonPropertyName("learning_goal")] public string LearningGoal { get; set; } = string.Empty;
    [JsonPropertyName("order")] public int Order { get; set; }
    [JsonPropertyName("lectures")] public List<GeneratedLecture> Lectures { get; set; } = new();
    [JsonPropertyName("tasks")] public List<GeneratedTask> Tasks { get; set; } = new();
}

public sealed class GeneratedLecture
{
    [JsonPropertyName("title")] public string Title { get; set; } = string.Empty;
    [JsonPropertyName("explanation")] public string Explanation { get; set; } = string.Empty;
    [JsonPropertyName("code_example")] public string? CodeExample { get; set; }
    [JsonPropertyName("order")] public int Order { get; set; }
}

public sealed class GeneratedTask
{
    [JsonPropertyName("title")] public string Title { get; set; } = string.Empty;
    [JsonPropertyName("description")] public string Description { get; set; } = string.Empty;
    [JsonPropertyName("instructions")] public string Instructions { get; set; } = string.Empty;
    [JsonPropertyName("starter_code")] public string StarterCode { get; set; } = string.Empty;
    [JsonPropertyName("order")] public int Order { get; set; }
    [JsonPropertyName("game_level")] public GeneratedGameLevel? GameLevel { get; set; }
    [JsonPropertyName("game_level_is_required")] public bool GameLevelIsRequired { get; set; }
}

public sealed class GeneratedGameLevel
{
    [JsonPropertyName("width")] public int Width { get; set; }
    [JsonPropertyName("height")] public int Height { get; set; }
    [JsonPropertyName("entities")] public List<GeneratedGameEntity> Entities { get; set; } = new();
    [JsonPropertyName("mechanics")] public GeneratedGameMechanics Mechanics { get; set; } = new();
}

public sealed class GeneratedGameEntity
{
    [JsonPropertyName("Id")] public int? Id { get; set; }
    [JsonPropertyName("Type")] public string Type { get; set; } = string.Empty;
    [JsonPropertyName("X")] public int X { get; set; }
    [JsonPropertyName("Y")] public int Y { get; set; }
}

public sealed class GeneratedGameMechanics
{
    [JsonPropertyName("CollectItems")] public bool CollectItems { get; set; }
    [JsonPropertyName("ExitRequiresAllItems")] public bool ExitRequiresAllItems { get; set; }
    [JsonPropertyName("WallCollision")] public bool WallCollision { get; set; }
}

public sealed class CourseSubmissionResponse
{
    [JsonPropertyName("id")] public int Id { get; set; }
    [JsonPropertyName("author_id")] public int AuthorId { get; set; }
    [JsonPropertyName("status")] public string Status { get; set; } = string.Empty;
    [JsonPropertyName("course")] public GeneratedCourse Course { get; set; } = new();
}
