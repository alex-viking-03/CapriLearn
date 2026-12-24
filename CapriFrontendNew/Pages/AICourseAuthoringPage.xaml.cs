using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Services;
using System.Net;
using System.Net.Http;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages;

public partial class AICourseAuthoringPage : Page
{
    private readonly UserResponse _user;
    private readonly ApiClient _api;
    private readonly UserSessionService _session;
    private readonly AICourseAuthoringService _authoring;
    private GeneratedCourse? _draft;
    private bool _busy;

    public AICourseAuthoringPage(UserResponse user, ApiClient api, UserSessionService session)
    {
        InitializeComponent();
        _user = user;
        _api = api;
        _session = session;
        _authoring = new AICourseAuthoringService(api);
    }

    private void Back_Click(object sender, RoutedEventArgs e) => BackToCourses();

    private async void Generate_Click(object sender, RoutedEventArgs e)
    {
        if (RequestBox.Text.Trim().Length < 10)
        {
            StatusText.Text = "Опишите задумку подробнее (не менее 10 символов).";
            return;
        }
        if (!int.TryParse(LessonCountBox.Text, out var count) || count is < 1 or > 30)
        {
            StatusText.Text = "Укажите от 1 до 30 уроков.";
            return;
        }
        var language = (LanguageBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "Python";
        await RunAsync(async () =>
        {
            var result = await _authoring.GenerateAsync(new GenerateCourseDraftRequest
            {
                Request = RequestBox.Text.Trim(), Language = language,
                Difficulty = DifficultyBox.SelectedIndex + 1, TargetAudience = AudienceBox.Text.Trim(),
                LessonCount = count, AdditionalRequirements = RequirementsBox.Text.Trim()
            });
            ApplyResult(result, "Курс сгенерирован как черновик. Проверьте содержание и при необходимости попросите Capri внести изменения.");
        });
    }

    private async void Revise_Click(object sender, RoutedEventArgs e)
    {
        if (_draft is null || string.IsNullOrWhiteSpace(RevisionBox.Text)) return;
        var previous = _draft;
        await RunAsync(async () =>
        {
            var result = await _authoring.ReviseAsync(new ReviseCourseDraftRequest
            {
                Course = previous, Request = RevisionBox.Text.Trim(), TargetAudience = AudienceBox.Text.Trim()
            });
            if (result?.Status == "ready" && result.Course is not null)
            {
                _draft = result.Course;
                ShowDraft();
                StatusText.Text = "Черновик обновлён. Проверьте изменения перед отправкой.";
            }
            else ApplyResult(result, "Черновик не изменён. Уточните запрос или добавьте требования.");
        });
    }

    private async void Submit_Click(object sender, RoutedEventArgs e)
    {
        if (_draft is null) return;
        if (MessageBox.Show($"Отправить «{_draft.Title}» на проверку модератору? После отправки курс станет доступен для модерации.",
                "Отправка курса", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
        await RunAsync(async () =>
        {
            var submitted = await _authoring.SubmitAsync(_draft);
            if (submitted is null) throw new InvalidOperationException();
            MessageBox.Show("Курс сохранён и отправлен на проверку.", "Курс отправлен", MessageBoxButton.OK, MessageBoxImage.Information);
            BackToCourses();
        });
    }

    private void ApplyResult(CourseDraftResult? result, string fallback)
    {
        if (result?.Status == "ready" && result.Course is not null)
        {
            _draft = result.Course;
            ShowDraft();
            StatusText.Text = fallback;
            return;
        }
        StatusText.Text = result?.Status switch
        {
            "needs_clarification" => "Capri просит уточнить задумку. Добавьте подробности в описание и попробуйте снова.",
            "out_of_scope" => "Capri пока не может подготовить такой курс. Попробуйте запрос, связанный с обучением программированию.",
            "unsupported_language" => "Выбранный язык пока не поддерживается. Выберите Python или C#.",
            _ => "Не удалось подготовить черновик. Уточните описание и повторите запрос."
        };
    }

    private void ShowDraft()
    {
        if (_draft is null) return;
        var root = new TreeViewItem { Header = $"Курс: {_draft.Title}", Tag = new PreviewNode("Курс", _draft) };
        foreach (var lesson in _draft.Lessons.OrderBy(x => x.Order))
        {
            var lessonNode = new TreeViewItem { Header = $"Урок {lesson.Order}: {lesson.Title}", Tag = new PreviewNode("Урок", lesson) };
            foreach (var lecture in lesson.Lectures.OrderBy(x => x.Order))
                lessonNode.Items.Add(new TreeViewItem { Header = $"Лекция: {lecture.Title}", Tag = new PreviewNode("Лекция", lecture) });
            foreach (var task in lesson.Tasks.OrderBy(x => x.Order))
            {
                var taskNode = new TreeViewItem { Header = $"Задание: {task.Title}", Tag = new PreviewNode("Задание", task) };
                if (task.GameLevel is not null)
                    taskNode.Items.Add(new TreeViewItem { Header = "Игровой уровень", Tag = new PreviewNode("Игровой уровень", task.GameLevel) });
                lessonNode.Items.Add(taskNode);
            }
            root.Items.Add(lessonNode);
        }
        PreviewTree.Items.Clear();
        PreviewTree.Items.Add(root);
        root.IsExpanded = true;
        foreach (TreeViewItem item in root.Items) item.IsExpanded = true;
        root.IsSelected = true;
        SubmitButton.IsEnabled = true;
        ReviseButton.IsEnabled = true;
    }

    private void PreviewTree_SelectedItemChanged(object sender, RoutedPropertyChangedEventArgs<object> e)
    {
        if (e.NewValue is not TreeViewItem { Tag: PreviewNode node }) return;
        PreviewTitle.Text = node.Title;
        PreviewCode.Visibility = Visibility.Collapsed;
        PreviewDetails.Text = node.Data switch
        {
            GeneratedCourse c => $"{c.Description}\n\nЯзык: {c.Language}\nСложность: {c.Difficulty}\nУроков: {c.Lessons.Count}",
            GeneratedLesson l => $"{l.Description}\n\nЦель обучения: {l.LearningGoal}\nЛекций: {l.Lectures.Count}\nЗаданий: {l.Tasks.Count}",
            GeneratedLecture l => l.Explanation,
            GeneratedTask t => $"{t.Description}\n\nИнструкции:\n{t.Instructions}",
            GeneratedGameLevel g => $"Поле: {g.Width} × {g.Height}\nСущностей: {g.Entities.Count}\n\n" + string.Join("\n", g.Entities.Select(x => $"{x.Type}: ({x.X}, {x.Y})")),
            _ => string.Empty
        };
        if (node.Data is GeneratedLecture { CodeExample: { Length: > 0 } code })
        {
            PreviewCode.Text = code;
            PreviewCode.Visibility = Visibility.Visible;
        }
        else if (node.Data is GeneratedTask { StarterCode: { Length: > 0 } starter })
        {
            PreviewCode.Text = starter;
            PreviewCode.Visibility = Visibility.Visible;
        }
    }

    private async Task RunAsync(Func<Task> action)
    {
        if (_busy) return;
        _busy = true;
        GenerateButton.IsEnabled = ReviseButton.IsEnabled = SubmitButton.IsEnabled = false;
        StatusText.Text = "Capri обрабатывает запрос…";
        try { await action(); }
        catch (SessionExpiredException)
        {
            Trace.TraceWarning("Course authoring request was rejected because the session expired (HTTP 401).");
        }
        catch (HttpRequestException ex)
        {
            var detail = ExtractBackendDetail(ex.Message);
            Trace.TraceError(
                "Course authoring HTTP request failed (status {0}): {1}",
                ex.StatusCode?.ToString() ?? "unavailable",
                RedactSensitive(detail));

            StatusText.Text = ex.StatusCode switch
            {
                HttpStatusCode.Forbidden => "У вас нет прав для этой операции.",
                HttpStatusCode.UnprocessableEntity or HttpStatusCode.BadRequest =>
                    $"Backend отклонил данные курса: {SummarizeBackendDetail(ex.Message)}",
                null => "Не удалось связаться с Backend. Проверьте, что Capri запущен.",
                _ => "Capri не выполнил запрос. Черновик сохранён на экране; попробуйте снова."
            };
        }
        catch (Exception ex)
        {
            Trace.TraceError(
                "Course authoring operation failed ({0}): {1}",
                ex.GetType().Name,
                RedactSensitive(ex.Message));
            StatusText.Text = "Операция не выполнена. Черновик сохранён на экране; попробуйте снова.";
        }
        finally
        {
            _busy = false;
            GenerateButton.IsEnabled = true;
            ReviseButton.IsEnabled = _draft is not null;
            SubmitButton.IsEnabled = _draft is not null;
        }
    }

    private static string ExtractBackendDetail(string responseBody)
    {
        try
        {
            using var document = JsonDocument.Parse(responseBody);
            if (!document.RootElement.TryGetProperty("detail", out var detail))
                return "Backend returned an error without detail.";

            if (detail.ValueKind == JsonValueKind.Array)
            {
                return string.Join("; ", detail.EnumerateArray().Select(item =>
                {
                    var location = item.TryGetProperty("loc", out var loc)
                        ? string.Join(".", loc.EnumerateArray().Select(part => part.ToString()))
                        : "request";
                    var message = item.TryGetProperty("msg", out var msg) ? msg.ToString() : "invalid value";
                    return $"{location}: {message}";
                }));
            }

            return RedactSensitive(detail.ToString());
        }
        catch (JsonException)
        {
            return "Backend returned a non-JSON error response.";
        }
    }

    private static string SummarizeBackendDetail(string responseBody)
    {
        var detail = ExtractBackendDetail(responseBody);
        return detail.Length <= 500 ? detail : detail[..500] + "…";
    }

    private static string RedactSensitive(string value)
    {
        value = Regex.Replace(value, @"(?i)(bearer\s+)[^\s,;]+", "$1[REDACTED]");
        value = Regex.Replace(value, @"(?i)\bsk-or-v1-[a-z0-9]+\b", "[REDACTED]");
        value = Regex.Replace(value, @"\beyJ[\w-]+\.[\w-]+\.[\w-]+\b", "[REDACTED]");
        return Regex.Replace(value, @"(?i)(api[_-]?key\s*[:=]\s*)[^\s,;]+", "$1[REDACTED]");
    }

    private void BackToCourses()
    {
        if (Window.GetWindow(this) is MainCapriWindow window)
            window.NavigateTo(new MyCoursesPage(_user, _api, _session));
    }

    private sealed record PreviewNode(string Title, object Data);
}
