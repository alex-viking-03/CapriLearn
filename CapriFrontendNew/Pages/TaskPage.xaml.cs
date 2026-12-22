using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Capri;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.GameEngine;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Models.Tasks;
using CapriFrontendNew.Services;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;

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
        private bool _isCorrect = false;
        private readonly int _lessonId;
        private readonly PythonBridgeService _pythonBridgeService = new();
        private GameLevelResponse? _currentLevel;

        public TaskPage(UserResponse user, List<TaskResponse> tasks, CourseProgressResponse course, int lessonId)
        {
            InitializeComponent();

            _user = user;
            _tasks = tasks;
            _lessonId = lessonId;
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

            await LoadCurrentTaskAsync();
        }

        private async Task LoadCurrentTaskAsync()
        {
            CapriResponseText.Text = string.Empty;

            var task = _tasks[_currentTaskIndex];

            TaskDescriptionText.Text = task.Description;
            TaskInstructionText.Text = task.Instraсtions;
            CodeEditor.Text = task.StarterCode;

            LessonDirective.Text =
                $"CAPRI / {_course.Language.ToUpper()} / ЛЕКЦИЯ {task.Order:D2}";

            LessonTitle.Text = task.Title;
            CourseName.Text = _course.Title;
            LanguageText.Text = _course.Language;

            await FillTaskFields();

            _currentLevel = await _apiClient.GetAsync<GameLevelResponse>(
                $"/api/game-levels/task/{task.Id}"
            );

            if (_currentLevel == null)
            {
                throw new Exception("Не удалось загрузить игровой уровень.");
            }

            MapSizeTextBlock.Text = $"{_currentLevel.Width}x{_currentLevel.Height}";

            GameBoard.LoadLevel(_currentLevel);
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

        private async void CheckSolutionButton_Click(object sender, RoutedEventArgs e)
        {
            OutputTextBlock.Text = string.Empty;
            CapriResponseText.Text = string.Empty;
            _isCorrect = false;
            NextTaskButton.IsEnabled = false;

            try
            {
                CheckSolutionButton.IsEnabled = false;
                GameBoard.ResetPlayer();

                if (_currentLevel == null)
                {
                    throw new Exception("Игровой уровень не загружен.");
                }

                string code = CodeEditor.Text;
                var response = await _pythonBridgeService.ExecuteAsync(code, _currentLevel);

                OutputTextBlock.Text = string.IsNullOrEmpty(response.Output)
                    ? "Программа ничего не вывела."
                    : response.Output;

                GameBoard.RenderEntities(response.Entities, showCollectedItems: true);
                await GameBoard.PlayHistoryAsync(response.History);

                bool completed = response.Status == "Completed";
                ResultStatusText.Text = "Capri проверяет решение...";
                string? verdict = null;

                try
                {
                    var request = new CapriSubmissionRequest
                    {
                        UserId = _user.Id,
                        TaskId = _tasks[_currentTaskIndex].Id,
                        Content = code,
                        GameResult = new CapriGameResult
                        {
                            IsSuccess = response.IsSuccess,
                            Status = response.Status,
                            Output = response.Output
                        }
                    };

                    var review = await _apiClient.PostAsync<CapriSubmissionRequest, CapriMessageResponse>(
                        "/api/capri/submit", request);

                    verdict = review?.Verdict;
                    CapriResponseText.Text = review?.Response ?? string.Empty;
                }
                catch (Exception)
                {
                    CapriResponseText.Text = "Capri сейчас недоступен.";
                }

                bool needsLevel = _currentLevel.Mechanics.RequireCompletion;

                _isCorrect = needsLevel
                    ? completed && verdict != "Fail"
                    : verdict == "Pass";
                NextTaskButton.IsEnabled = _isCorrect;

                ResultStatusText.Text =
                    needsLevel && !completed ? "Уровень не пройден."
                    : verdict == "Fail" ? "Задание пока выполнено не полностью."
                    : verdict == "Pass" ? "Задание выполнено!"
                    : needsLevel ? "Уровень пройден. Проверить код не удалось."
                    : "Проверить код не удалось, попробуй ещё раз.";
            }
            catch (InvalidOperationException ex)
            {
                ResultStatusText.Text = ex.Message;
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "Ошибка", MessageBoxButton.OK, MessageBoxImage.Error);
            }
            finally
            {
                CheckSolutionButton.IsEnabled = true;
            }
        }

        private async void NextTaskButton_Click(object sender, RoutedEventArgs e)
        {
            if (!_isCorrect)
                return;

            if (_currentTaskIndex == _tasks.Count - 1)
            {
                NextTaskButton.IsEnabled = false;
                NextTaskButton.Content = "Сохраняем прогресс...";

                try
                {
                    var result = await _apiClient.PostAsync<LessonProgressResponse>(
                        $"/api/lesson-progress/{_user.Id}/{_lessonId}/complete");

                    if (result == null || !result.IsCompleted)
                    {
                        throw new Exception("Сервер не подтвердил завершение урока.");
                    }

                    if (Window.GetWindow(this) is MainCapriWindow window)
                    {
                        window.NavigateTo(new LessonCompletePage(
                            _user,
                            _course,
                            _lessonId,
                            () => window.NavigateTo(new CoursePage(_user, _course))
                        ));
                    }
                }
                catch (Exception ex)
                {
                    MessageBox.Show(
                        $"Не удалось сохранить прогресс: {ex.Message}",
                        "Ошибка",
                        MessageBoxButton.OK,
                        MessageBoxImage.Error);

                    NextTaskButton.IsEnabled = true;
                    NextTaskButton.Content = "Завершить урок";
                }

                return;
            }

            _currentTaskIndex++;

            _isCorrect = false;
            NextTaskButton.IsEnabled = false;

            await LoadCurrentTaskAsync();

            ResultStatusText.Text = string.Empty;

            if (_currentTaskIndex == _tasks.Count - 1)
            {
                NextTaskButton.Content = "Завершить урок";
            }
            else
            {
                NextTaskButton.Content = "Следующее задание →";
            }
        }

        private void ResetGameButton_Click(object sender, RoutedEventArgs e)
        {
            GameBoard.ResetPlayer();
        }

        private void ClearConsoleButton_Click(object sender, RoutedEventArgs e)
        {
            OutputTextBlock.Text = string.Empty;
        }
    }
}
