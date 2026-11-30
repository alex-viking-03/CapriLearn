using CapriFrontendNew.Models;
using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;
using System.Xml.Serialization;

namespace CapriFrontendNew.Pages
{
    public partial class TaskPage : Page
    {
        private readonly UserResponse _user;
        private readonly TaskResponse _task;
        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient = new ApiClient();
        public TaskPage(UserResponse user, TaskResponse task, CourseProgressResponse course)
        {
            InitializeComponent();

            _user = user;
            _task = task;
            _course = course;

            Loaded += TaskPage_Loaded;
        }

        private async void TaskPage_Loaded(object sender, RoutedEventArgs e)
        {
            UsernameText.Text = _user.Username ?? "User";

            if (!string.IsNullOrWhiteSpace(UsernameText.Text))
            {
                UserInitialsText.Text = _user.Username.Substring(0, 1).ToUpper();
            }
            else
            {
                UserInitialsText.Text = "U";
            }

            TaskDescriptionText.Text = _task.Description;
            CodeEditor.Text = _task.StarterCode;

            LessonDirective.Text = $"CAPRI / {_course.Language.ToUpper()} / ЛЕКЦИЯ {_task.Order:D2}";

            LessonTitle.Text = _task.Title;
            CourseName.Text = _course.Title;

            LanguageText.Text = _course.Language;
        }
    }
}
