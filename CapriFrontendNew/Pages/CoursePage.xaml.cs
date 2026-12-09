using CapriFrontendNew.Models;
using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class CoursePage : Page
    {
        private readonly UserResponse _user;
        private LessonResponse? _nextLesson;
        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient = new ApiClient();

        public CoursePage(UserResponse user, CourseProgressResponse course)
        {
            InitializeComponent();

            _user = user;
            _course = course;

            UsernameText.Text = _user.Username;

            if (!string.IsNullOrWhiteSpace(_user.Username))
            {
                UserInitialsText.Text = _user.Username.Substring(0, 1).ToUpper();
            }

            CourseTitleText.Text = _course.Title;

            if (_course.Description != null)
            {
                CourseDescriptionText.Text = _course.Description;
            }
            else
            {
                CourseDescriptionText.Text = string.Empty;
            }

            Loaded += CourseWindow_Loaded;
        }

        private async void CourseWindow_Loaded(object sender, RoutedEventArgs e)
        {
            try
            {
                var lessons = await _apiClient.GetAsync<List<LessonResponse>>($"/api/lessons/course/{_course.CourseId}");
                
                SetNextLecture(lessons);

                CourseProgressText.Text = $"{_course.CompletedTasks} из {_course.AmountOfTasks} уроков";
                CourseProgressBar.Value = _course.Percentage;
                CourseLevelText.Text = $"Уровень сложности: {_course.Difficulty}";
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error:\n{ex.Message}",
                    "Error",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }

        private void SetNextLecture(List<LessonResponse> lessons)
        {
            var orderedLessons = lessons.OrderBy(t => t.Order).ToList();
            TasksItemsControl.ItemsSource = orderedLessons;

            _nextLesson = orderedLessons.FirstOrDefault();

            if (_nextLesson == null)
            {
                NextMissionTitleText.Text = "Все задания завершены";
                NextMissionDescriptionText.Text = "В этом курсе пока нет заданий на выполнение";
                StartMissionButton.IsEnabled = false;
                return;
            }

            NextMissionDescriptionText.Text = _nextLesson.Description;
            NextMissionTitleText.Text = _nextLesson.Title;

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
                window.NavigateTo(new LessonPage(_nextLesson, _user, _course));
            }
        }

        private void MainButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow mainCapriWindow)
            {
                mainCapriWindow.NavigateTo(new MainHubPage(_user));
            }
        }
    }
}
