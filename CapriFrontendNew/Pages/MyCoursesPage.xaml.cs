using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Services;
using System.Net;
using System.Net.Http;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace CapriFrontendNew.Pages
{
    public partial class MyCoursesPage : Page
    {
        private readonly UserResponse _user;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _session;
        private bool _loading;

        public MyCoursesPage(UserResponse user, ApiClient apiClient, UserSessionService session)
        {
            InitializeComponent();
            _user = user;
            _apiClient = apiClient;
            _session = session;
            ModerationButton.Visibility = IsPrivileged ? Visibility.Visible : Visibility.Collapsed;
            Loaded += async (_, _) => await LoadCoursesAsync();
        }

        private async Task LoadCoursesAsync()
        {
            if (_loading) return;
            _loading = true;
            StatusText.Text = "Загружаем курсы…";
            try
            {
                var courses = await _apiClient.GetAsync<List<CourseAuthoringResponse>>("/api/courses?my_courses=true") ?? new();
                var items = new List<CourseListItem>();
                foreach (var course in courses)
                {
                    var lessons = await _apiClient.GetAsync<List<LessonResponse>>($"/api/lessons/course/{course.Id}") ?? new();
                    items.Add(new CourseListItem(course, lessons.Count, IsPrivileged));
                }
                CoursesList.ItemsSource = items;
                StatusText.Text = items.Count == 0
                    ? "У вас пока нет курсов. Создайте первый курс, чтобы начать."
                    : $"Курсов: {items.Count}";
            }
            catch (SessionExpiredException)
            {
                // ApiClient clears the session and returns to Login.
            }
            catch (Exception ex)
            {
                StatusText.Text = AuthoringErrorFormatter.Format(ex);
            }
            finally
            {
                _loading = false;
            }
        }

        private bool IsPrivileged => _user.Role is "Admin" or "Moderator";

        private void Back_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new MainHubPage(_user, _apiClient, _session));
        }

        private void Create_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new AICourseAuthoringPage(_user, _apiClient, _session));
        }

        private void CreateManual_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new CourseEditorPage(_user, _apiClient, _session));
        }

        private void Moderation_Click(object sender, RoutedEventArgs e)
        {
            if (IsPrivileged && Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new CourseModerationPage(_user, _apiClient, _session));
        }

        private CourseListItem? GetItem(object sender) =>
            (sender as FrameworkElement)?.DataContext as CourseListItem;

        private void Edit_Click(object sender, RoutedEventArgs e)
        {
            if (GetItem(sender) is not { } item) return;
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new CourseEditorPage(_user, _apiClient, _session, item.Course.Id));
        }

        private async void Submit_Click(object sender, RoutedEventArgs e)
        {
            if (GetItem(sender) is not { } item) return;
            try
            {
                await _apiClient.PostAsync<CourseAuthoringResponse>($"/api/courses/{item.Course.Id}/submit-for-review");
                await LoadCoursesAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Archive_Click(object sender, RoutedEventArgs e)
        {
            if (GetItem(sender) is not { } item) return;
            if (MessageBox.Show("Архивировать опубликованный курс?", "Архивирование курса", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes)
                return;
            try
            {
                await _apiClient.PostAsync<CourseAuthoringResponse>($"/api/courses/{item.Course.Id}/archive");
                await LoadCoursesAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Reset_Click(object sender, RoutedEventArgs e)
        {
            if (GetItem(sender) is not { } item) return;
            if (MessageBox.Show("Вернуть отклонённый курс в Draft для исправлений?", "Редактирование курса", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes)
                return;
            try
            {
                await _apiClient.PostAsync<CourseAuthoringResponse>($"/api/courses/{item.Course.Id}/reset-to-draft");
                await LoadCoursesAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Delete_Click(object sender, RoutedEventArgs e)
        {
            if (GetItem(sender) is not { } item) return;
            if (MessageBox.Show(
                    $"Удалить курс «{item.Course.Title}»? Учебные материалы курса также будут удалены.",
                    "Удаление курса",
                    MessageBoxButton.YesNo,
                    MessageBoxImage.Warning) != MessageBoxResult.Yes)
                return;

            try
            {
                await _apiClient.DeleteAsync<ActionMessageResponse>($"/api/courses/{item.Course.Id}/delete");
                await LoadCoursesAsync();
            }
            catch (SessionExpiredException) { }
            catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.Conflict)
            {
                if (IsPrivileged && item.Course.Status == "Published")
                {
                    var result = MessageBox.Show(
                        "Курс содержит историю обучения и не может быть удалён. Архивировать его?",
                        "Удаление невозможно",
                        MessageBoxButton.YesNo,
                        MessageBoxImage.Information);
                    if (result == MessageBoxResult.Yes)
                        await ArchiveAfterConflictAsync(item.Course.Id);
                }
                else if (item.Course.Status == "Archived")
                {
                    MessageBox.Show(
                        "Курс уже архивирован, но содержит историю обучения и не может быть удалён.",
                        "Удаление невозможно",
                        MessageBoxButton.OK,
                        MessageBoxImage.Information);
                }
                else
                {
                    MessageBox.Show(
                        "Курс содержит историю обучения и не может быть удалён. Попросите модератора архивировать опубликованный курс.",
                        "Удаление невозможно",
                        MessageBoxButton.OK,
                        MessageBoxImage.Information);
                }
            }
            catch (Exception ex) { ShowError(ex); }
        }

        private async Task ArchiveAfterConflictAsync(int courseId)
        {
            try
            {
                await _apiClient.PostAsync<CourseAuthoringResponse>($"/api/courses/{courseId}/archive");
                await LoadCoursesAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private static void ShowError(Exception ex) => MessageBox.Show(
            AuthoringErrorFormatter.Format(ex), "Ошибка", MessageBoxButton.OK, MessageBoxImage.Error);
    }

    public sealed class CourseListItem
    {
        public CourseAuthoringResponse Course { get; }
        public string Summary { get; }
        public Brush StatusBrush { get; }
        public bool CanEdit { get; }
        public bool CanSubmit { get; }
        public bool CanReset { get; }
        public bool CanArchive { get; }

        public CourseListItem(CourseAuthoringResponse course, int lessonCount, bool privileged)
        {
            Course = course;
            Summary = $"{course.Language} · сложность {course.Difficulty} · уроков: {lessonCount}";
            StatusBrush = course.Status switch
            {
                "Published" => new SolidColorBrush(Color.FromRgb(0x8C, 0xEB, 0xFF)),
                "PendingReview" => new SolidColorBrush(Color.FromRgb(0xF2, 0xC9, 0x6D)),
                "Rejected" => new SolidColorBrush(Color.FromRgb(0xFF, 0x8B, 0x8B)),
                "Archived" => new SolidColorBrush(Color.FromRgb(0xA3, 0xA8, 0xB5)),
                _ => new SolidColorBrush(Color.FromRgb(0xD5, 0xFF, 0x62))
            };
            CanEdit = course.Status is "Draft" or "Rejected" ||
                (privileged && course.Status == "PendingReview");
            CanSubmit = course.Status == "Draft";
            CanReset = course.Status == "Rejected";
            CanArchive = privileged && course.Status == "Published";
        }
    }
}
