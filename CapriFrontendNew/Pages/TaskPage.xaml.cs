
using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Capri;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.GameEngine;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Models.Tasks;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class TaskPage : Page
    {
        private readonly UserResponse _user;
        private readonly List<TaskResponse> _tasks;
        private int _currentTaskIndex = 0;

        private readonly CourseProgressResponse _course;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;

        private bool _isCorrect = false;
        private readonly int _lessonId;

        private readonly PythonBridgeService _pythonBridgeService = new();
        private GameLevelResponse? _currentLevel;

        public TaskPage(
            UserResponse user,
            List<TaskResponse> tasks,
            CourseProgressResponse course,
            int lessonId,
            ApiClient apiClient,
            UserSessionService userSessionService)
        {
            InitializeComponent();

            _user = user;
            _tasks = tasks;
            _lessonId = lessonId;
            _course = course;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            Loaded += TaskPage_Loaded;
        }

        private async void TaskPage_Loaded(object sender, RoutedEventArgs e)
        {
            string username = _user.Username ?? "User";

            UsernameText.Text = username;
            UserInitialsText.Text = !string.IsNullOrWhiteSpace(username)
                ? username.Substring(0, 1).ToUpper()
                : "U";

            try
            {
                if (_tasks.Count == 0)
                {
                    throw new InvalidOperationException(
                        "В этом уроке нет заданий.");
                }

                await LoadCurrentTaskAsync();
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session
                // and queued navigation to Login.
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    ex.Message,
                    "Ошибка загрузки задания",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }

        private async Task LoadCurrentTaskAsync()
        {
            CapriResponseText.Text = string.Empty;
            OutputTextBlock.Text = string.Empty;
            ResultStatusText.Text = string.Empty;

            var task = _tasks[_currentTaskIndex];

            TaskDescriptionText.Text = task.Description;
            TaskInstructionText.Text = task.Instructions;
            CodeEditor.Text = task.StarterCode;

            LessonDirective.Text =
                $"CAPRI / {_course.Language.ToUpper()} / ЛЕКЦИЯ {task.Order:D2}";

            LessonTitle.Text = task.Title;
            CourseName.Text = _course.Title;
            LanguageText.Text = _course.Language;

            // Сбрасываем предыдущий игровой уровень.
            _currentLevel = null;

            // Загружаем GameLevel только тогда,
            // когда он обязателен для выполнения задания.
            if (task.GameLevelIsRequired)
            {
                _currentLevel = await _apiClient.GetAsync<GameLevelResponse>(
                    $"/api/game-levels/task/{task.Id}"
                );

                if (_currentLevel == null)
                {
                    throw new InvalidOperationException(
                        "Для этого задания обязателен игровой уровень, " +
                        "но сервер его не вернул.");
                }

                MapSizeTextBlock.Text =
                    $"{_currentLevel.Width}x{_currentLevel.Height}";

                GameBoard.LoadLevel(_currentLevel);
            }
        }

        private void MainButton_Click(object sender, RoutedEventArgs e)
        {
            if (sender is not Button)
                return;

            if (Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(
                    new MainHubPage(
                        _user,
                        _apiClient,
                        _userSessionService));
            }
        }

        private void CompanyButton_Click(object sender, RoutedEventArgs e)
        {
            if (sender is not Button)
                return;

            if (Window.GetWindow(this) is MainCapriWindow window)
            {
                window.NavigateTo(
                    new CoursePage(
                        _user,
                        _course,
                        _apiClient,
                        _userSessionService));
            }
        }

        private async void CheckSolutionButton_Click(
            object sender,
            RoutedEventArgs e)
        {
            OutputTextBlock.Text = string.Empty;
            CapriResponseText.Text = string.Empty;

            _isCorrect = false;
            NextTaskButton.IsEnabled = false;

            try
            {
                CheckSolutionButton.IsEnabled = false;

                var task = _tasks[_currentTaskIndex];

                string code = CodeEditor.Text;

                string? verdict = null;
                bool gameCompleted = false;

                CapriGameResult? gameResult = null;
                CodeExecutionResponse? executionResult = null;

                ResultStatusText.Text = "Проверяем решение...";

                // Игровое выполнение необходимо только для заданий,
                // в которых GameLevelIsRequired == true.
                if (task.GameLevelIsRequired)
                {
                    if (_currentLevel == null)
                    {
                        throw new InvalidOperationException(
                            "Обязательный игровой уровень не загружен.");
                    }

                    GameBoard.ResetPlayer();

                    GameExecutionResponse response;

                    try
                    {
                        response = await _pythonBridgeService.ExecuteAsync(
                            code,
                            _currentLevel);
                    }
                    catch (Exception ex)
                    {
                        response = new GameExecutionResponse
                        {
                            IsSuccess = false,
                            Status = "ExecutionError",
                            Error = ex.Message
                        };
                    }

                    OutputTextBlock.Text =
                        FormatExecutionOutput(response.Output, response.Stderr, response.Error);

                    GameBoard.RenderEntities(
                        response.Entities,
                        showCollectedItems: true);

                    await GameBoard.PlayHistoryAsync(response.History);

                    gameCompleted = response.Status == "Completed";

                    gameResult = new CapriGameResult
                    {
                        IsSuccess = response.IsSuccess,
                        Status = response.Status,
                        Output = response.Output,
                        Stderr = response.Stderr,
                        ErrorMessage = response.Error
                    };
                }
                else
                {
                    executionResult = await _pythonBridgeService.ExecuteCodeAsync(code);
                    OutputTextBlock.Text = FormatExecutionOutput(
                        executionResult.Stdout,
                        executionResult.Stderr,
                        executionResult.ErrorMessage);
                }

                // Отправляем решение на проверку Capri.
                // GameResult будет null для обычных заданий.
                ResultStatusText.Text = "Capri проверяет решение...";

                try
                {
                    var request = new CapriSubmissionRequest
                    {
                        TaskId = task.Id,
                        Content = code,
                        ExecutionResult = executionResult,
                        GameResult = gameResult
                    };

                    var review =
                        await _apiClient.PostAsync<
                            CapriSubmissionRequest,
                            CapriMessageResponse>(
                                "/api/capri/submit",
                                request);

                    verdict = review?.Verdict;
                    CapriResponseText.Text =
                        review?.Response ?? string.Empty;
                }
                catch (SessionExpiredException)
                {
                    return;
                }
                catch (Exception)
                {
                    CapriResponseText.Text =
                        "Capri сейчас недоступен.";
                }

                // Прохождение игрового уровня обязательно только тогда,
                // когда это предусмотрено его механиками.
                bool needsLevelCompletion =
                    task.GameLevelIsRequired &&
                    _currentLevel?.Mechanics.RequireCompletion == true;

                _isCorrect =
                    verdict == "Pass" &&
                    (!needsLevelCompletion || gameCompleted);

                NextTaskButton.IsEnabled = _isCorrect;

                ResultStatusText.Text =
                    needsLevelCompletion && !gameCompleted
                        ? "Уровень не пройден."
                    : verdict == "Fail"
                        ? "Задание пока выполнено не полностью."
                    : verdict == "Pass"
                        ? "Задание выполнено!"
                    : needsLevelCompletion && gameCompleted
                        ? "Уровень пройден. Проверить код не удалось."
                    : "Проверить код не удалось, попробуй ещё раз.";
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session
                // and queued navigation to Login.
            }
            catch (InvalidOperationException ex)
            {
                ResultStatusText.Text = ex.Message;
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    ex.Message,
                    "Ошибка",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
            finally
            {
                CheckSolutionButton.IsEnabled = true;
            }
        }

        private static string FormatExecutionOutput(string stdout, string stderr, string? error)
        {
            var sections = new List<string>();
            if (!string.IsNullOrEmpty(stdout))
                sections.Add(stdout.TrimEnd());
            if (!string.IsNullOrEmpty(stderr))
                sections.Add($"[stderr]\n{stderr.TrimEnd()}");
            if (!string.IsNullOrEmpty(error) && !stderr.Contains(error, StringComparison.Ordinal))
                sections.Add($"[ошибка]\n{error}");

            return sections.Count == 0
                ? "Программа ничего не вывела."
                : string.Join("\n", sections);
        }

        private async void NextTaskButton_Click(
            object sender,
            RoutedEventArgs e)
        {
            if (!_isCorrect)
                return;

            // Последнее задание урока.
            if (_currentTaskIndex == _tasks.Count - 1)
            {
                NextTaskButton.IsEnabled = false;
                NextTaskButton.Content = "Сохраняем прогресс...";

                try
                {
                    var result =
                        await _apiClient.PostAsync<LessonProgressResponse>(
                            $"/api/lesson-progress/{_lessonId}/complete");

                    if (result == null || !result.IsCompleted)
                    {
                        throw new Exception(
                            "Сервер не подтвердил завершение урока.");
                    }

                    if (Window.GetWindow(this) is MainCapriWindow window)
                    {
                        window.NavigateTo(
                            new LessonCompletePage(
                                _user,
                                _course,
                                _lessonId,
                                () => window.NavigateTo(
                                    new CoursePage(
                                        _user,
                                        _course,
                                        _apiClient,
                                        _userSessionService)),
                                _apiClient,
                                _userSessionService));
                    }
                }
                catch (SessionExpiredException)
                {
                    // ApiClient has already cleared the session
                    // and queued navigation to Login.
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

            // Переход к следующему заданию.
            _currentTaskIndex++;

            _isCorrect = false;
            NextTaskButton.IsEnabled = false;

            try
            {
                await LoadCurrentTaskAsync();
            }
            catch (SessionExpiredException)
            {
                // ApiClient has already cleared the session
                // and queued navigation to Login.
                return;
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    ex.Message,
                    "Ошибка загрузки задания",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error);

                return;
            }

            if (_currentTaskIndex == _tasks.Count - 1)
            {
                NextTaskButton.Content = "Завершить урок";
            }
            else
            {
                NextTaskButton.Content = "Следующее задание →";
            }
        }

        private void ResetGameButton_Click(
            object sender,
            RoutedEventArgs e)
        {
            if (_currentLevel != null)
            {
                GameBoard.ResetPlayer();
            }
        }

        private void ClearConsoleButton_Click(
            object sender,
            RoutedEventArgs e)
        {
            OutputTextBlock.Text = string.Empty;
        }
    }
}
