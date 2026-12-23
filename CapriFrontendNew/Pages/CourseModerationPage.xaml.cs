using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Models.Tasks;
using CapriFrontendNew.Services;
using System.Net;
using System.Net.Http;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages;

public partial class CourseModerationPage : Page
{
    private readonly UserResponse _user;
    private readonly ApiClient _api;
    private readonly UserSessionService _session;
    private bool _loading;
    private bool _decision;

    public CourseModerationPage(UserResponse user, ApiClient api, UserSessionService session)
    {
        InitializeComponent();
        _user = user; _api = api; _session = session;
        if (user.Role is not ("Admin" or "Moderator"))
        {
            StatusText.Text = "Очередь доступна только модератору или администратору.";
            return;
        }
        Loaded += async (_, _) => await LoadQueueAsync();
    }

    private async Task LoadQueueAsync()
    {
        if (_loading) return;
        _loading = true;
        StatusText.Text = "Загружаем очередь…";
        try
        {
            var courses = await _api.GetAsync<List<CourseAuthoringResponse>>("/api/courses/moderation/queue") ?? new();
            QueueList.ItemsSource = courses.Select(c => new QueueItem(c)).ToList();
            StatusText.Text = courses.Count == 0 ? "Очередь пуста." : $"На проверке: {courses.Count}";
        }
        catch (SessionExpiredException) { }
        catch { StatusText.Text = "Не удалось загрузить очередь. Проверьте подключение и права доступа."; }
        finally { _loading = false; }
    }

    private async void QueueList_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (QueueList.SelectedItem is not QueueItem item) return;
        var ownModerationBlocked = _user.Role == "Moderator" && item.Course.AuthorId == _user.Id;
        ApproveButton.IsEnabled = RejectButton.IsEnabled = !ownModerationBlocked && !_decision;
        StatusText.Text = ownModerationBlocked
            ? "Модератор не может проверять собственный курс. Администратор может выполнить эту проверку."
            : "Загружаем учебную структуру…";
        CourseSummary.Text = $"{item.Course.Title}\nАвтор ID: {item.Course.AuthorId} · {item.Course.Language} · сложность {item.Course.Difficulty}\n{item.Course.Description}";
        ContentTree.Items.Clear();
        var selectedCourseId = item.Course.Id;
        try
        {
            var lessons = await _api.GetAsync<List<LessonResponse>>($"/api/lessons/course/{selectedCourseId}") ?? new();
            if (!IsCurrentSelection(selectedCourseId)) return;
            foreach (var lesson in lessons.OrderBy(x => x.Order))
            {
                var lessonNode = new TreeViewItem { Header = $"Урок {lesson.Order}: {lesson.Title}\n{lesson.Description}" };
                try
                {
                    var lectures = await _api.GetAsync<List<LectureAuthoringResponse>>($"/api/lecture/{lesson.Id}/lesson_lecture") ?? new();
                    if (!IsCurrentSelection(selectedCourseId)) return;
                    foreach (var lecture in lectures.OrderBy(x => x.Order))
                    {
                        var lectureText = $"Лекция: {lecture.Title}\n{lecture.Explanation}";
                        if (!string.IsNullOrWhiteSpace(lecture.CodeExample)) lectureText += $"\n\nПример кода:\n{lecture.CodeExample}";
                        lessonNode.Items.Add(new TreeViewItem { Header = lectureText });
                    }
                    var tasks = await _api.GetAsync<List<TaskResponse>>($"/api/tasks/{lesson.Id}/tasks") ?? new();
                    if (!IsCurrentSelection(selectedCourseId)) return;
                    foreach (var task in tasks.OrderBy(x => x.Order))
                    {
                        var taskNode = new TreeViewItem { Header = $"Задание: {task.Title}\n{task.Description}\n{task.Instructions}" };
                        if (!string.IsNullOrWhiteSpace(task.StarterCode)) taskNode.Items.Add(new TreeViewItem { Header = $"Стартовый код:\n{task.StarterCode}" });
                        try
                        {
                            var level = await _api.GetAsync<GameLevelAuthoringResponse>($"/api/game-levels/task/{task.Id}");
                            if (!IsCurrentSelection(selectedCourseId)) return;
                            if (level is not null) taskNode.Items.Add(CreateGameLevelNode(level));
                        }
                        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.NotFound) { }
                        taskNode.IsExpanded = true;
                        lessonNode.Items.Add(taskNode);
                    }
                }
                catch (SessionExpiredException) { throw; }
                catch
                {
                    if (!IsCurrentSelection(selectedCourseId)) return;
                    lessonNode.Items.Add(new TreeViewItem { Header = "Не удалось загрузить часть содержимого." });
                }
                if (!IsCurrentSelection(selectedCourseId)) return;
                lessonNode.IsExpanded = true;
                ContentTree.Items.Add(lessonNode);
            }
            if (!IsCurrentSelection(selectedCourseId)) return;
            if (lessons.Count == 0) StatusText.Text = "У курса пока нет уроков.";
            else if (!ownModerationBlocked) StatusText.Text = "Содержимое доступно только для чтения. Проверьте структуру перед решением.";
        }
        catch (SessionExpiredException) { }
        catch
        {
            if (IsCurrentSelection(selectedCourseId)) StatusText.Text = "Не удалось загрузить содержимое курса.";
        }
    }

    private async void Approve_Click(object sender, RoutedEventArgs e)
    {
        if (QueueList.SelectedItem is not QueueItem item) return;
        if (MessageBox.Show($"Опубликовать курс «{item.Course.Title}»?", "Подтверждение публикации", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
        await DecideAsync(item, true);
    }

    private async void Reject_Click(object sender, RoutedEventArgs e)
    {
        if (QueueList.SelectedItem is not QueueItem item) return;
        if (MessageBox.Show($"Отклонить курс «{item.Course.Title}»?", "Подтверждение отклонения", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
        await DecideAsync(item, false);
    }

    private async Task DecideAsync(QueueItem item, bool approve)
    {
        if (_decision) return;
        _decision = true; ApproveButton.IsEnabled = RejectButton.IsEnabled = false;
        try
        {
            if (approve)
                await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{item.Course.Id}/moderation/approve");
            else
                await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{item.Course.Id}/moderation/reject");
            StatusText.Text = approve ? "Курс опубликован." : "Курс отклонён.";
            await LoadQueueAsync();
        }
        catch (SessionExpiredException) { }
        catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.Forbidden)
        { StatusText.Text = "Backend запретил действие: проверьте роль и правило запрета самопроверки."; }
        catch { StatusText.Text = "Решение не сохранено. Очередь и выбранный курс сохранены на экране; повторите попытку."; }
        finally { _decision = false; if (QueueList.SelectedItem is QueueItem current) ApproveButton.IsEnabled = RejectButton.IsEnabled = !(_user.Role == "Moderator" && current.Course.AuthorId == _user.Id); }
    }

    private async void Refresh_Click(object sender, RoutedEventArgs e) => await LoadQueueAsync();
    private void Back_Click(object sender, RoutedEventArgs e)
    {
        if (Window.GetWindow(this) is MainCapriWindow window) window.NavigateTo(new MyCoursesPage(_user, _api, _session));
    }

    private sealed class QueueItem(CourseAuthoringResponse course)
    {
        public CourseAuthoringResponse Course { get; } = course;
        public string Display => $"{Course.Title}\n{Course.Language} · автор ID {Course.AuthorId}";
    }

    private bool IsCurrentSelection(int courseId) =>
        QueueList.SelectedItem is QueueItem selected && selected.Course.Id == courseId;

    private static TreeViewItem CreateGameLevelNode(GameLevelAuthoringResponse level)
    {
        var node = new TreeViewItem { Header = $"GameLevel: {level.Width} × {level.Height}; сущностей: {level.Entities.Count}" };
        node.Items.Add(new TreeViewItem { Header = $"Размер поля: ширина {level.Width}, высота {level.Height}" });
        node.Items.Add(new TreeViewItem { Header = $"Количество сущностей: {level.Entities.Count}" });
        var entitiesNode = new TreeViewItem { Header = "Игровые сущности" };
        foreach (var entity in level.Entities)
        {
            var id = ReadProperty(entity, "Id", "id");
            var type = ReadProperty(entity, "Type", "type") ?? "(тип не указан)";
            var x = ReadProperty(entity, "X", "x") ?? "?";
            var y = ReadProperty(entity, "Y", "y") ?? "?";
            var idLabel = string.IsNullOrWhiteSpace(id) || id == "null" ? string.Empty : $" · ID: {id}";
            entitiesNode.Items.Add(new TreeViewItem { Header = $"{type} · X: {x}, Y: {y}{idLabel}" });
        }
        node.Items.Add(entitiesNode);
        var mechanicsNode = new TreeViewItem { Header = "Игровые механики" };
        mechanicsNode.Items.Add(new TreeViewItem { Header = $"CollectItems: {ReadProperty(level.Mechanics, "CollectItems") ?? "не указано"}" });
        mechanicsNode.Items.Add(new TreeViewItem { Header = $"ExitRequiresAllItems: {ReadProperty(level.Mechanics, "ExitRequiresAllItems") ?? "не указано"}" });
        mechanicsNode.Items.Add(new TreeViewItem { Header = $"WallCollision: {ReadProperty(level.Mechanics, "WallCollision") ?? "не указано"}" });
        node.Items.Add(mechanicsNode);
        return node;
    }

    private static string? ReadProperty(JsonElement element, params string[] names)
    {
        if (element.ValueKind != JsonValueKind.Object) return null;
        foreach (var property in element.EnumerateObject())
            if (names.Any(name => string.Equals(name, property.Name, StringComparison.OrdinalIgnoreCase)))
                return property.Value.ValueKind == JsonValueKind.Null ? null : property.Value.ToString();
        return null;
    }
}
