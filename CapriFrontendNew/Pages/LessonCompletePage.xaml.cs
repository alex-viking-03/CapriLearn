using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    /// <summary>
    /// Логика взаимодействия для LessonCompletePage.xaml
    /// </summary>
    public partial class LessonCompletePage : Page
    {
        private readonly UserResponse _user;
        private readonly CourseProgressResponse _course;
        private readonly int _lessonId;
        private readonly Action _onNextLesson;

        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;

        public LessonCompletePage(
            UserResponse user,
            CourseProgressResponse course,
            int lessonId,
            Action onNextLesson,
            ApiClient apiClient,
            UserSessionService userSessionService)
        {
            InitializeComponent();

            _user = user;
            _course = course;
            _lessonId = lessonId;
            _onNextLesson = onNextLesson;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            LessonTitleText.Text = $"Урок завершён: {_course.Title}";
        }

        private void NextLessonButton_Click(object sender, RoutedEventArgs e)
        {
            _onNextLesson.Invoke();
        }

        private void MainMenuButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new MainHubPage(_user, _apiClient, _userSessionService));
            }
        }
    }
}
