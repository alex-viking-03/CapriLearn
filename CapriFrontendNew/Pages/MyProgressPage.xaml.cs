using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class MyProgressPage : Page
    {
        private readonly UserResponse _user;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _session;

        public MyProgressPage(UserResponse user, ApiClient apiClient, UserSessionService session)
        {
            InitializeComponent();
            _user = user;
            _apiClient = apiClient;
            _session = session;
            Loaded += async (_, _) => await LoadProgressAsync();
        }

        private async Task LoadProgressAsync()
        {
            StatusText.Text = "Загружаем прогресс…";
            try
            {
                var courses = await _apiClient.GetAsync<List<CourseProgressResponse>>("/api/courses/me/progress") ?? new();
                var withProgress = courses.Where(course => course.HasProgress).ToList();
                var completed = withProgress
                    .Where(IsCompleted)
                    .OrderBy(course => course.Title, StringComparer.CurrentCultureIgnoreCase)
                    .ToList();
                var inProgress = withProgress
                    .Where(course => !IsCompleted(course))
                    .OrderByDescending(course => course.Percentage)
                    .ThenBy(course => course.Title, StringComparer.CurrentCultureIgnoreCase)
                    .ToList();

                InProgressCourses.ItemsSource = inProgress;
                CompletedCourses.ItemsSource = completed;
                InProgressEmptyText.Visibility = inProgress.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
                CompletedEmptyText.Visibility = completed.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
                StatusText.Text = string.Empty;
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session and queued navigation to Login.
            }
            catch (Exception ex)
            {
                StatusText.Text = $"Не удалось загрузить прогресс: {ex.Message}";
            }
        }

        private static bool IsCompleted(CourseProgressResponse course) =>
            course.AmountOfTasks > 0 && course.CompletedTasks >= course.AmountOfTasks;

        private void OpenCourse_Click(object sender, RoutedEventArgs e)
        {
            if (sender is not FrameworkElement { DataContext: CourseProgressResponse course })
                return;
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new CoursePage(_user, course, _apiClient, _session));
        }

        private void Back_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new MainHubPage(_user, _apiClient, _session));
        }
    }
}
