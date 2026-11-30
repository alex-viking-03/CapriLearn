using CapriFrontendNew.Models;
using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Collections.ObjectModel;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace CapriFrontendNew.Pages
{
    public partial class LessonPage : Page
    {
        private readonly TaskResponse _task;
        private readonly UserResponse _user;
        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient = new ApiClient();
        public ObservableCollection<LectureResponse> Lectures { get; } = new();
        public LessonPage(TaskResponse task, UserResponse user, CourseProgressResponse course)
        {
            InitializeComponent();
            _task = task;
            _user = user;
            _course = course;

            Loaded += LessonPage_Loaded;
        }

        private async void LessonPage_Loaded(object sender, RoutedEventArgs e)
        {
            if(!string.IsNullOrWhiteSpace(_user.Username))
            {
                UsernameText.Text = _user.Username;
                UserInitialsText.Text = _user.Username.Substring(0, 1);
            }

            LessonDirective.Text = $"CAPRI/{_course.Language.ToUpper()}/УРОК {_task.Order:D2}";
            LessonTitle.Text = _task.Title;
            CourseName.Text = _course.Title;

            var lectures = await _apiClient.GetAsync<List<LectureResponse>>($"/api/task_lecture/task/{_task.Id}/task_lecture");
            
            if(lectures == null)
            {
                MessageBox.Show("There is no lectures",
                    "Error",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
                return;
            }

            SetLectures(lectures);
        }

        public void SetLectures(IEnumerable<LectureResponse> lectures)
        {
            Lectures.Clear();
            foreach(var lecture in lectures.OrderBy(l => l.Order))
            {
                Lectures.Add(lecture);
            }
        }

        private void MainButton_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new MainHubPage(_user));
            }
        }

        private void LectureContent_Click(object sender, RoutedEventArgs e)
        {
            if(sender is not Button button ||
                button.CommandParameter is not LectureResponse lecture)
            {
                return;
            }

            var lectureBlock = FindVisualChildren<FrameworkElement>(this)
                .FirstOrDefault(element =>
                element.Name == "LectureBlock" &&
                element.DataContext == lecture);

            lectureBlock?.BringIntoView();
        }

        private static IEnumerable<T> FindVisualChildren<T>(
            DependencyObject parent) where T: DependencyObject
        {
            for (int i = 0; i < VisualTreeHelper.GetChildrenCount(parent); i++)
            {
                var child = VisualTreeHelper.GetChild(parent, i);

                if (child is T result)
                {
                    yield return result;
                }

                foreach (var descendant in FindVisualChildren<T>(child))
                {
                    yield return descendant;
                }
            }
        }

        private void TaskButton_Click(object sender, RoutedEventArgs e)
        {
            if(sender is MainCapriWindow window)
            {
                window.NavigateTo(new TaskPage(_user, _task, _course));
            }
        }
    }
}
