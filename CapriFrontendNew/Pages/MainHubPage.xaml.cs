using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Services;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class MainHubPage : Page
    {
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;
        private readonly UserResponse _user;
        private CancellationTokenSource? _filterDelay;
        private int _courseLoadVersion;
        private bool _suppressFilterEvents;
        public MainHubPage(UserResponse user, ApiClient apiClient, UserSessionService userSessionService)
        {
            InitializeComponent();
            _user = user;
            _apiClient = apiClient;
            _userSessionService = userSessionService;
            AdminUsersButton.Visibility = user.Role == "Admin" ? Visibility.Visible : Visibility.Collapsed;

            UsernameText.Text = user.Username;

            if (!string.IsNullOrWhiteSpace(user.Username))
            {
                UserInitialsText.Text = user.Username.Substring(0, 1).ToUpper();
            }

            Loaded += (_, _) => ScheduleCourseRefresh(debounce: false);
        }

        private void CourseFilter_TextChanged(object sender, TextChangedEventArgs e)
        {
            ScheduleCourseRefresh(debounce: true);
        }

        private void CourseFilter_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            ScheduleCourseRefresh(debounce: true);
        }

        private void ApplyCourseFiltersButton_Click(object sender, RoutedEventArgs e)
        {
            ScheduleCourseRefresh(debounce: false);
        }

        private void ResetCourseFiltersButton_Click(object sender, RoutedEventArgs e)
        {
            _suppressFilterEvents = true;
            CourseSearchBox.Clear();
            CourseDifficultyFilter.Clear();
            CourseLanguageFilter.SelectedIndex = 0;
            _suppressFilterEvents = false;
            ScheduleCourseRefresh(debounce: false);
        }

        private void ScheduleCourseRefresh(bool debounce)
        {
            if (_suppressFilterEvents)
                return;

            int version = Interlocked.Increment(ref _courseLoadVersion);
            _filterDelay?.Cancel();
            _filterDelay?.Dispose();
            _filterDelay = new CancellationTokenSource();
            _ = RefreshCourseListAsync(version, _filterDelay.Token, debounce);
        }

        private async Task RefreshCourseListAsync(int version, CancellationToken cancellationToken, bool debounce)
        {
            try
            {
                if (debounce)
                    await Task.Delay(300, cancellationToken);

                if (version != Volatile.Read(ref _courseLoadVersion))
                    return;

                string difficultyText = CourseDifficultyFilter.Text.Trim();
                if (!string.IsNullOrEmpty(difficultyText) &&
                    (!int.TryParse(difficultyText, NumberStyles.None, CultureInfo.InvariantCulture, out int parsedDifficulty) || parsedDifficulty < 1))
                {
                    CourseFilterStatus.Text = "Сложность должна быть целым числом от 1.";
                    return;
                }

                var query = new List<string>();
                string search = CourseSearchBox.Text.Trim();
                if (!string.IsNullOrEmpty(search))
                    query.Add($"search={Uri.EscapeDataString(search)}");

                string? language = (CourseLanguageFilter.SelectedItem as ComboBoxItem)?.Tag as string;
                if (!string.IsNullOrWhiteSpace(language))
                    query.Add($"language={Uri.EscapeDataString(language)}");
                if (!string.IsNullOrEmpty(difficultyText))
                    query.Add($"difficulty={difficultyText}");

                CourseFilterStatus.Text = "Загружаем курсы...";
                string endpoint = "/api/courses" + (query.Count == 0 ? string.Empty : "?" + string.Join("&", query));
                var catalog = await _apiClient.GetAsync<List<CourseAuthoringResponse>>(endpoint) ?? new();
                if (version != Volatile.Read(ref _courseLoadVersion))
                    return;
                CoursesItemControl.ItemsSource = catalog;
                CourseFilterStatus.Text = catalog.Count == 0 ? "Курсы не найдены." : string.Empty;
            }
            catch (OperationCanceledException)
            {
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session and queued navigation to Login.
            }
            catch (Exception ex)
            {
                if (version == Volatile.Read(ref _courseLoadVersion))
                    CourseFilterStatus.Text = $"Не удалось загрузить курсы: {ex.Message}";
            }
        }

        private void AdminUsersButton_Click(object sender, RoutedEventArgs e)
        {
            if (_user.Role != "Admin")
                return;

            if (Window.GetWindow(this) is MainCapriWindow mainWindow)
                mainWindow.NavigateTo(new AdminUsersPage(_user, _apiClient));
        }

        private void ContinueButton_Clicked(object sender, RoutedEventArgs e)
        {
            if (sender is not FrameworkElement element || element.DataContext is not CourseAuthoringResponse course)
                return;

            var progressCourse = new CourseProgressResponse
            {
                CourseId = course.Id,
                Title = course.Title,
                Description = course.Description,
                Difficulty = course.Difficulty,
                Language = course.Language
            };
            if (Window.GetWindow(this) is MainCapriWindow mainWindow)
                mainWindow.NavigateTo(new CoursePage(_user, progressCourse, _apiClient, _userSessionService));
        }

        private void MyCoursesButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow mainWindow)
                mainWindow.NavigateTo(new MyCoursesPage(_user, _apiClient, _userSessionService));
        }

        private void ProgressButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow mainWindow)
                mainWindow.NavigateTo(new MyProgressPage(_user, _apiClient, _userSessionService));
        }

        private void ExitButton_Click(object sender, RoutedEventArgs e)
        {
            _userSessionService.SignOut();
            Application.Current.Shutdown();
        }
    }
}
