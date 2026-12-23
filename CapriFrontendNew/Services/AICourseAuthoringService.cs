using CapriFrontendNew.Models.Course;

namespace CapriFrontendNew.Services;

internal sealed class AICourseAuthoringService(ApiClient api)
{
    public Task<CourseDraftResult?> GenerateAsync(GenerateCourseDraftRequest request) =>
        api.PostAsync<GenerateCourseDraftRequest, CourseDraftResult>("/api/courses/ai/generate", request);

    public Task<CourseDraftResult?> ReviseAsync(ReviseCourseDraftRequest request) =>
        api.PostAsync<ReviseCourseDraftRequest, CourseDraftResult>("/api/courses/ai/revise", request);

    public Task<CourseSubmissionResponse?> SubmitAsync(GeneratedCourse course) =>
        api.PostAsync<CourseSubmissionRequest, CourseSubmissionResponse>("/api/courses/ai/submit", new CourseSubmissionRequest { Course = course });

    private sealed class CourseSubmissionRequest
    {
        [System.Text.Json.Serialization.JsonPropertyName("course")]
        public GeneratedCourse Course { get; set; } = new();
    }
}
