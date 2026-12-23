using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Services;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class MainHubPage : Page
    {
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;
        private readonly UserResponse _user;
        public MainHubPage(UserResponse user, ApiClient apiClient, UserSessionService userSessionService)
        {
            InitializeComponent();
            _user = user;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            UsernameText.Text = user.Username;

            if (!string.IsNullOrWhiteSpace(user.Username))
            {
                UserInitialsText.Text = user.Username.Substring(0, 1).ToUpper();
            }

            Loaded += MainHubWindow_Loaded;
        }

        private async void MainHubWindow_Loaded(object sender, RoutedEventArgs e)
        {
            try
            {
                var courses = await _apiClient.GetAsync<List<CourseProgressResponse>>("/api/courses/me/progress");

                foreach (var course in courses)
                {
                    Debug.WriteLine($"Курс: {course.Title}");
                    Debug.WriteLine($"Следующий урок: {course.NextLessonId}");

                    foreach (var lesson in course.Lessons)
                    {
                        Debug.WriteLine(
                            $"{lesson.Order}. {lesson.Title} | Completed: {lesson.IsCompleted} | Next: {lesson.IsNext}"
                        );
                    }
                }

                CoursesItemControl.ItemsSource = courses;
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session and queued navigation to Login.
            }
            catch(Exception ex)
            {
                MessageBox.Show(
                    $"Не удалось загрузить курсы:\n{ex.Message}",
                    "Ошибка",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }

        private void ContinueButton_Clicked(object sender, RoutedEventArgs e)
        {
            if(sender is not FrameworkElement element)
            {
                return;
            }

            if(element.DataContext is not CourseProgressResponse course)
            {
                return;
            }

            if(Window.GetWindow(this) is MainCapriWindow mainWindow)
            {
                mainWindow.NavigateTo(new CoursePage(_user, course, _apiClient, _userSessionService));
            }
        }

        private void MyCoursesButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow mainWindow)
                mainWindow.NavigateTo(new MyCoursesPage(_user, _apiClient, _userSessionService));
        }

        private void ExitButton_Click(object sender, RoutedEventArgs e)
        {
            _userSessionService.SignOut();
            Application.Current.Shutdown();
        }
    }
}
