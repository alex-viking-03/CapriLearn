using CapriFrontendNew.Models;
using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;
using System.Text.Json;
using System.Linq;
using System.Windows.Media.Animation;

namespace CapriFrontendNew.Pages
{
    public partial class TaskPage : Page
    {
        private readonly UserResponse _user;
        private readonly List<TaskResponse> _tasks;
        public List<TaskCaseResponse> TestCases { get; set; } = new List<TaskCaseResponse>();
        private int _currentTaskIndex = 0;
        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient = new ApiClient();
        public TaskPage(UserResponse user, List<TaskResponse> tasks, CourseProgressResponse course)
        {
            InitializeComponent();

            _user = user;
            _tasks = tasks;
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

            TaskDescriptionText.Text = _tasks[_currentTaskIndex].Description;
            CodeEditor.Text = _tasks[_currentTaskIndex].StarterCode;

            LessonDirective.Text = $"CAPRI / {_course.Language.ToUpper()} / ЛЕКЦИЯ {_tasks[_currentTaskIndex].Order:D2}";

            LessonTitle.Text = _tasks[_currentTaskIndex].Title;
            CourseName.Text = _course.Title;

            await FillTaskFields();

            LanguageText.Text = _course.Language;
        }

        private async Task GetTestCases()
        {
            var testCases = await _apiClient.GetAsync<List<TaskCaseResponse>>($"/api/tasks/{_tasks[_currentTaskIndex].Id}/test-cases");
            TestCases.Clear();

            foreach(var testCase in testCases.Where(x => !x.IsHidden).OrderBy(x => x.Id))
            {
                TestCases.Add(testCase);
            }
        }

        private async Task FillTaskFields()
        {
            await GetTestCases();

            var testCase = TestCases.FirstOrDefault();

            ExampleInputText.Text = testCase == null ||
                                    testCase.InputData.ValueKind == JsonValueKind.Null ||
                                    testCase.InputData.ValueKind == JsonValueKind.Undefined ||
                                    (testCase.InputData.ValueKind == JsonValueKind.Object &&
                                     !testCase.InputData.EnumerateObject().Any())
            ? "Входные данные отсутствуют"
            : testCase.InputData.GetRawText();

            ExampleOutputText.Text = testCase?.ExpectedResult.TryGetProperty("output", out var output) == true
                                    ? output.GetString() ?? "Выходные данные отсутствуют"
                                    : "Выходные данные отсутствуют";
        }

        private void MainButton_Click(object sender, RoutedEventArgs e)
        {
            if(sender is not Button)
            {
                return;
            }

            if(Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new MainHubPage(_user));
            }
        }

        private void CompanyButton_Click(object sender, RoutedEventArgs e)
        {
            if (sender is not Button)
            {
                return;
            }

            if (Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(new CoursePage(_user, _course));
            }
        }
    }
}
