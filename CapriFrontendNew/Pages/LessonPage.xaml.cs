using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.Lecture;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Models.Tasks;
using CapriFrontendNew.Services;
using System.Collections.ObjectModel;
using System.Diagnostics.CodeAnalysis;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace CapriFrontendNew.Pages
{
    public partial class LessonPage : Page
    {
        private readonly LessonWithProgressResponse _lesson;
        private readonly UserResponse _user;
        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;
        public ObservableCollection<LectureResponse> Lectures { get; } = new();

        public List<TaskResponse> Tasks {  get; } = new();

        public LessonPage(
            LessonWithProgressResponse lesson,
            UserResponse user,
            CourseProgressResponse course,
            ApiClient apiClient,
            UserSessionService userSessionService)
        {
            InitializeComponent();
            _lesson = lesson;
            _user = user;
            _course = course;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            Loaded += LessonPage_Loaded;
        }

        private async void LessonPage_Loaded(object sender, RoutedEventArgs e)
        {
            if(!string.IsNullOrWhiteSpace(_user.Username))
            {
                UsernameText.Text = _user.Username;
                UserInitialsText.Text = _user.Username.Substring(0, 1);
            }

            LessonDirective.Text = $"CAPRI/{_course.Language.ToUpper()}/УРОК {_lesson.Order:D2}";
            LessonTitle.Text = _lesson.Title;
            CourseName.Text = _course.Title;

            try
            {
                await GetTasks();

                var lectures = await _apiClient.GetAsync<List<LectureResponse>>($"/api/lecture/{_lesson.Id}/lesson_lecture");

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
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session and queued navigation to Login.
            }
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
                window.NavigateTo(new MainHubPage(_user, _apiClient, _userSessionService));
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
            if(Tasks == null)
            {
                return;
            }

            if(Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new TaskPage(_user, Tasks, _course, _lesson.Id, _apiClient, _userSessionService));
            }
        }

        private async Task GetTasks()
        {
            var tasks = await _apiClient.GetAsync<List<TaskResponse>>($"/api/tasks/{_lesson.Id}/tasks");

            if(tasks == null)
            {
                MessageBox.Show("There are no tasks");
                return;
            }

            Tasks.Clear();

            foreach(var task in tasks)
            {
                Tasks.Add(task);
            }
        }
    }
}
