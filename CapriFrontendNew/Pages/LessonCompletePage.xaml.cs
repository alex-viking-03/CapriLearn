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

        private readonly ApiClient _apiClient = new ApiClient();

        public LessonCompletePage(
            UserResponse user,
            CourseProgressResponse course,
            int lessonId,
            Action onNextLesson)
        {
            InitializeComponent();

            _user = user;
            _course = course;
            _lessonId = lessonId;
            _onNextLesson = onNextLesson;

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
                window.NavigateTo(new MainHubPage(_user));
            }
        }
    }
}
