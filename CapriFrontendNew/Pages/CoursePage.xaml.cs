using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Services;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class CoursePage : Page
    {
        private readonly UserResponse _user;
        private CourseProgressResponse _course;
        private LessonWithProgressResponse? _nextLesson;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;

        public CoursePage(
            UserResponse user,
            CourseProgressResponse course,
            ApiClient apiClient,
            UserSessionService userSessionService)
        {
            InitializeComponent();

            _user = user;
            _course = course;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            UsernameText.Text = _user.Username;

            if (!string.IsNullOrWhiteSpace(_user.Username))
            {
                UserInitialsText.Text = _user.Username.Substring(0, 1).ToUpper();
            }

            CourseTitleText.Text = _course.Title;
            CourseDescriptionText.Text = _course.Description ?? string.Empty;

            Loaded += CourseWindow_Loaded;
        }

        private async void CourseWindow_Loaded(object sender, RoutedEventArgs e)
        {
            try
            {
                var courses = await _apiClient.GetAsync<List<CourseProgressResponse>>(
                    "/api/courses/me/progress"
                );

                var updatedCourse = courses?.FirstOrDefault(
                    course => course.CourseId == _course.CourseId
                );

                if (updatedCourse == null)
                {
                    MessageBox.Show("Не удалось загрузить прогресс курса.");
                    return;
                }

                _course = updatedCourse;

                SetNextLecture(_course.Lessons);

                CourseProgressText.Text =
                    $"{_course.CompletedTasks} из {_course.AmountOfTasks} уроков";

                CourseProgressBar.Value = _course.Percentage;
                CourseLevelText.Text = $"Уровень сложности: {_course.Difficulty}";
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session and queued navigation to Login.
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    $"Ошибка загрузки курса:\n{ex.Message}",
                    "Ошибка",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error
                );
            }
        }

        private void SetNextLecture(List<LessonWithProgressResponse> lessons)
        {
            var orderedLessons = lessons.OrderBy(lesson => lesson.Order).ToList();

            TasksItemsControl.ItemsSource = orderedLessons;

            _nextLesson = orderedLessons.FirstOrDefault(lesson => lesson.IsNext);

            if (_nextLesson == null)
            {
                NextMissionTitleText.Text = "Все уроки завершены";
                NextMissionDescriptionText.Text =
                    "Поздравляем! Ты прошёл весь курс.";

                StartMissionButton.IsEnabled = false;
                return;
            }

            NextMissionTitleText.Text = _nextLesson.Title;
            NextMissionDescriptionText.Text = _nextLesson.Description;

            StartMissionButton.IsEnabled = true;
        }

        private void StartMissionButton_Click(object sender, RoutedEventArgs e)
        {
            if (_nextLesson == null)
            {
                MessageBox.Show("В этом курсе нет доступных заданий");
                return;
            }

            if(sender is not FrameworkElement element)
            {
                return;
            }


            if(Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new LessonPage(_nextLesson, _user, _course, _apiClient, _userSessionService));
            }
        }

        private void MainButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow mainCapriWindow)
            {
                mainCapriWindow.NavigateTo(new MainHubPage(_user, _apiClient, _userSessionService));
            }
        }
    }
}
