using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Models.Course;
using CapriFrontendNew.Models.Lecture;
using CapriFrontendNew.Models.Lesson;
using CapriFrontendNew.Models.Tasks;
using CapriFrontendNew.Services;
using System.Net;
using System.Net.Http;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class CourseEditorPage : Page
    {
        private readonly UserResponse _user;
        private readonly ApiClient _api;
        private readonly UserSessionService _session;
        private int? _courseId;
        private CourseAuthoringResponse? _course;
        private LectureAuthoringResponse? _lecture;
        private TaskResponse? _task;
        private GameLevelAuthoringResponse? _gameLevel;
        private bool _syncingSelection;
        private bool _loading;

        public CourseEditorPage(UserResponse user, ApiClient api, UserSessionService session, int? courseId = null)
        {
            InitializeComponent();
            _user = user;
            _api = api;
            _session = session;
            _courseId = courseId;
            Loaded += Page_Loaded;
        }

        private async void Page_Loaded(object sender, RoutedEventArgs e)
        {
            if (_loading) return;
            _loading = true;
            try
            {
                if (_courseId is null)
                {
                    HeaderText.Text = "Создать курс";
                    StatusText.Text = "Новый курс будет сохранён как DRAFT.";
                    SetPermissions();
                    return;
                }
                await LoadCourseAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
            finally { _loading = false; }
        }

        private async Task LoadCourseAsync()
        {
            if (_courseId is null) return;
            _course = await _api.GetAsync<CourseAuthoringResponse>($"/api/courses/{_courseId}");
            if (_course is null)
                throw new HttpRequestException("Course not found", null, HttpStatusCode.NotFound);

            HeaderText.Text = _course.Title;
            StatusText.Text = $"Статус: {_course.Status}";
            CourseTitleBox.Text = _course.Title;
            CourseDescriptionBox.Text = _course.Description;
            LanguageBox.SelectedIndex = _course.Language == "C#" ? 1 : 0;
            DifficultyBox.Text = _course.Difficulty.ToString();
            SetPermissions();
            await LoadLessonsAsync();
        }

        private bool IsPrivileged => _user.Role is "Admin" or "Moderator";

        private bool CanManage => _course is not null &&
            _course.Status is not ("Published" or "Archived") &&
            (IsPrivileged || (_course.AuthorId == _user.Id && _course.Status is "Draft" or "Rejected"));

        private void SetPermissions()
        {
            var canManage = _courseId is null || CanManage;
            CourseTitleBox.IsEnabled = canManage;
            CourseDescriptionBox.IsEnabled = canManage;
            LanguageBox.IsEnabled = canManage;
            DifficultyBox.IsEnabled = canManage;
            SaveCourseButton.IsEnabled = canManage;
            StructurePanel.IsEnabled = _courseId is not null && CanManage;
            var isOwner = _course is not null && _course.AuthorId == _user.Id;
            ResetButton.Visibility = isOwner && _course?.Status == "Rejected" ? Visibility.Visible : Visibility.Collapsed;
            SubmitButton.Visibility = isOwner && _course?.Status == "Draft" ? Visibility.Visible : Visibility.Collapsed;
            ArchiveButton.Visibility = IsPrivileged && _course?.Status == "Published" ? Visibility.Visible : Visibility.Collapsed;
            DeleteButton.Visibility = _course is not null && (isOwner || IsPrivileged) ? Visibility.Visible : Visibility.Collapsed;
        }

        private async void SaveCourse_Click(object sender, RoutedEventArgs e)
        {
            if (string.IsNullOrWhiteSpace(CourseTitleBox.Text) || string.IsNullOrWhiteSpace(CourseDescriptionBox.Text))
            {
                MessageBox.Show("Укажите название и описание курса.", "Проверьте данные", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }
            if (!int.TryParse(DifficultyBox.Text, out var difficulty) || difficulty < 1)
            {
                MessageBox.Show("Сложность должна быть целым числом не меньше 1.", "Проверьте данные", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            var language = (LanguageBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "Python";
            var request = new CourseAuthoringRequest
            {
                Title = CourseTitleBox.Text.Trim(),
                Description = CourseDescriptionBox.Text.Trim(),
                Language = language,
                Difficulty = difficulty
            };
            try
            {
                CourseAuthoringResponse? response;
                if (_courseId is null)
                {
                    response = await _api.PostAsync<CourseAuthoringRequest, CourseAuthoringResponse>("/api/courses", request);
                }
                else
                {
                    response = await _api.PutAsync<CourseAuthoringRequest, CourseAuthoringResponse>($"/api/courses/{_courseId}/update", request);
                }
                if (response is null) return;
                _courseId = response.Id;
                _course = response;
                HeaderText.Text = response.Title;
                StatusText.Text = $"Статус: {response.Status}. Изменения сохранены.";
                SetPermissions();
                if (LessonsList.Items.Count == 0)
                    await LoadLessonsAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async Task LoadLessonsAsync(int? selectId = null)
        {
            if (_courseId is null) return;
            var lessons = await _api.GetAsync<List<LessonResponse>>($"/api/lessons/course/{_courseId}") ?? new();
            _syncingSelection = true;
            LessonsList.ItemsSource = lessons.OrderBy(x => x.Order).ToList();
            LessonsList.SelectedItem = lessons.FirstOrDefault(x => x.Id == selectId) ?? lessons.OrderBy(x => x.Order).FirstOrDefault();
            _syncingSelection = false;
            if (LessonsList.SelectedItem is LessonResponse lesson)
                await LoadLessonContentAsync(lesson);
            else
                ClearLessonEditors();
        }

        private async void LessonsList_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            if (_syncingSelection) return;
            if (LessonsList.SelectedItem is LessonResponse lesson)
            {
                try { await LoadLessonContentAsync(lesson); }
                catch (SessionExpiredException) { }
                catch (Exception ex) { ShowError(ex); }
            }
            else ClearLessonEditors();
        }

        private async Task LoadLessonContentAsync(LessonResponse lesson, int? selectLectureId = null, int? selectTaskId = null)
        {
            var lessonId = lesson.Id;
            LessonTitleBox.Text = lesson.Title;
            LessonDescriptionBox.Text = lesson.Description;
            LessonOrderBox.Text = lesson.Order.ToString();
            var lectures = await _api.GetAsync<List<LectureAuthoringResponse>>($"/api/lecture/{lessonId}/lesson_lecture") ?? new();
            if ((LessonsList.SelectedItem as LessonResponse)?.Id != lessonId) return;

            var tasks = await _api.GetAsync<List<TaskResponse>>($"/api/tasks/{lessonId}/tasks") ?? new();
            if ((LessonsList.SelectedItem as LessonResponse)?.Id != lessonId) return;

            _syncingSelection = true;
            LecturesList.ItemsSource = lectures.OrderBy(x => x.Order).ToList();
            TasksList.ItemsSource = tasks.OrderBy(x => x.Order).ToList();
            LecturesList.SelectedItem = lectures.FirstOrDefault(x => x.Id == selectLectureId) ?? lectures.OrderBy(x => x.Order).FirstOrDefault();
            TasksList.SelectedItem = tasks.FirstOrDefault(x => x.Id == selectTaskId) ?? tasks.OrderBy(x => x.Order).FirstOrDefault();
            _syncingSelection = false;
            SetLectureEditor(LecturesList.SelectedItem as LectureAuthoringResponse);
            await SetTaskEditorAsync(TasksList.SelectedItem as TaskResponse);
            if ((LessonsList.SelectedItem as LessonResponse)?.Id != lessonId) return;
        }

        private void ClearLessonEditors()
        {
            LessonTitleBox.Clear(); LessonDescriptionBox.Clear(); LessonOrderBox.Clear();
            _syncingSelection = true;
            LecturesList.ItemsSource = null; TasksList.ItemsSource = null;
            _syncingSelection = false;
            SetLectureEditor(null);
            _ = SetTaskEditorAsync(null);
        }

        private async void AddLesson_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) { TellSaveCourseFirst(); return; }
            var order = (LessonsList.ItemsSource as IEnumerable<LessonResponse>)?.Select(x => x.Order).DefaultIfEmpty(0).Max() + 1 ?? 1;
            try
            {
                var lesson = await _api.PostAsync<LessonAuthoringRequest, LessonResponse>("/api/lessons/", new LessonAuthoringRequest
                {
                    CourseId = _courseId.Value, Title = "Новый урок", Description = string.Empty, Order = order
                });
                if (lesson is not null) await LoadLessonsAsync(lesson.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void SaveLesson_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) { TellSaveCourseFirst(); return; }
            if (string.IsNullOrWhiteSpace(LessonTitleBox.Text) || !int.TryParse(LessonOrderBox.Text, out var order) || order < 1)
            {
                MessageBox.Show("Укажите название урока и положительный номер порядка.", "Проверьте данные", MessageBoxButton.OK, MessageBoxImage.Information); return;
            }
            var selected = LessonsList.SelectedItem as LessonResponse;
            var request = new LessonAuthoringRequest { CourseId = _courseId.Value, Title = LessonTitleBox.Text.Trim(), Description = LessonDescriptionBox.Text.Trim(), Order = order };
            try
            {
                var lesson = selected is null
                    ? await _api.PostAsync<LessonAuthoringRequest, LessonResponse>("/api/lessons/", request)
                    : await _api.PutAsync<LessonAuthoringRequest, LessonResponse>($"/api/lessons/{selected.Id}/update", request);
                if (lesson is not null) await LoadLessonsAsync(lesson.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void DeleteLesson_Click(object sender, RoutedEventArgs e)
        {
            if (LessonsList.SelectedItem is not LessonResponse lesson) return;
            if (MessageBox.Show("Удалить урок и весь его учебный материал?", "Удаление урока", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
            try { await _api.DeleteAsync<ActionMessageResponse>($"/api/lessons/{lesson.Id}/delete"); await LoadLessonsAsync(); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private void SetLectureEditor(LectureAuthoringResponse? lecture)
        {
            _lecture = lecture;
            LectureTitleBox.Text = lecture?.Title ?? string.Empty;
            LectureExplanationBox.Text = lecture?.Explanation ?? string.Empty;
            LectureCodeBox.Text = lecture?.CodeExample ?? string.Empty;
            LectureOrderBox.Text = lecture?.Order.ToString() ?? "1";
        }

        private void LecturesList_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            if (!_syncingSelection) SetLectureEditor(LecturesList.SelectedItem as LectureAuthoringResponse);
        }

        private async void AddLecture_Click(object sender, RoutedEventArgs e)
        {
            if (LessonsList.SelectedItem is not LessonResponse lesson) { MessageBox.Show("Сначала выберите урок."); return; }
            var order = (LecturesList.ItemsSource as IEnumerable<LectureAuthoringResponse>)?.Select(x => x.Order).DefaultIfEmpty(0).Max() + 1 ?? 1;
            try
            {
                var item = await _api.PostAsync<LectureAuthoringRequest, LectureAuthoringResponse>("/api/lecture/", new LectureAuthoringRequest { LessonId = lesson.Id, Title = "Новая Lecture", Explanation = string.Empty, Order = order });
                if (item is not null) await LoadLessonContentAsync(lesson, selectLectureId: item.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void SaveLecture_Click(object sender, RoutedEventArgs e)
        {
            if (LessonsList.SelectedItem is not LessonResponse lesson) return;
            if (string.IsNullOrWhiteSpace(LectureTitleBox.Text) || !int.TryParse(LectureOrderBox.Text, out var order) || order < 1)
            { MessageBox.Show("Укажите название блока и положительный номер порядка."); return; }
            var request = new LectureAuthoringRequest { LessonId = lesson.Id, Title = LectureTitleBox.Text.Trim(), Explanation = LectureExplanationBox.Text.Trim(), CodeExample = string.IsNullOrWhiteSpace(LectureCodeBox.Text) ? null : LectureCodeBox.Text, Order = order };
            try
            {
                var item = _lecture is null
                    ? await _api.PostAsync<LectureAuthoringRequest, LectureAuthoringResponse>("/api/lecture/", request)
                    : await _api.PutAsync<LectureAuthoringRequest, LectureAuthoringResponse>($"/api/lecture/{_lecture.Id}", request);
                if (item is not null) await LoadLessonContentAsync(lesson, selectLectureId: item.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void DeleteLecture_Click(object sender, RoutedEventArgs e)
        {
            if (_lecture is null) return;
            if (MessageBox.Show("Удалить этот смысловой блок?", "Удаление Lecture", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
            var lesson = LessonsList.SelectedItem as LessonResponse;
            try { await _api.DeleteAsync<ActionMessageResponse>($"/api/lecture/{_lecture.Id}"); if (lesson is not null) await LoadLessonContentAsync(lesson); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private void SetTaskEditor(TaskResponse? task)
        {
            _task = task;
            TaskTitleBox.Text = task?.Title ?? string.Empty;
            TaskDescriptionBox.Text = task?.Description ?? string.Empty;
            TaskInstructionsBox.Text = task?.Instructions ?? string.Empty;
            TaskStarterCodeBox.Text = task?.StarterCode ?? string.Empty;
            TaskOrderBox.Text = task?.Order.ToString() ?? "1";
        }

        private async void TasksList_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            if (_syncingSelection) return;
            try { await SetTaskEditorAsync(TasksList.SelectedItem as TaskResponse); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async Task SetTaskEditorAsync(TaskResponse? task)
        {
            SetTaskEditor(task);
            _gameLevel = null;
            if (task is null)
            {
                GameLevelPanel.Visibility = Visibility.Collapsed;
                return;
            }
            GameLevelPanel.Visibility = Visibility.Visible;
            try
            {
                var taskId = task.Id;
                var gameLevel = await _api.GetAsync<GameLevelAuthoringResponse>($"/api/game-levels/task/{taskId}");
                if (_task?.Id != taskId || (TasksList.SelectedItem as TaskResponse)?.Id != taskId) return;
                _gameLevel = gameLevel;
                if (_gameLevel is not null)
                {
                    GameWidthBox.Text = _gameLevel.Width.ToString();
                    GameHeightBox.Text = _gameLevel.Height.ToString();
                    GameEntitiesBox.Text = JsonSerializer.Serialize(_gameLevel.Entities, JsonOptions);
                    GameMechanicsBox.Text = _gameLevel.Mechanics.ValueKind == JsonValueKind.Undefined
                        ? "{}" : JsonSerializer.Serialize(_gameLevel.Mechanics, JsonOptions);
                    SaveGameLevelButton.Content = "Сохранить GameLevel";
                    DeleteGameLevelButton.IsEnabled = true;
                }
                else PrepareNewGameLevel();
            }
            catch (SessionExpiredException) { throw; }
            catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.NotFound)
            {
                if (_task?.Id == task.Id && (TasksList.SelectedItem as TaskResponse)?.Id == task.Id)
                    PrepareNewGameLevel();
            }
        }

        private static readonly JsonSerializerOptions JsonOptions = new() { WriteIndented = true };

        private void PrepareNewGameLevel()
        {
            _gameLevel = null;
            GameWidthBox.Text = "8"; GameHeightBox.Text = "8";
            GameEntitiesBox.Text = "[]";
            GameMechanicsBox.Text = "{\"collect_items\":true,\"exit_requires_all_items\":true,\"wall_collision\":true,\"require_completion\":true}";
            SaveGameLevelButton.Content = "Создать GameLevel";
            DeleteGameLevelButton.IsEnabled = false;
        }

        private async void AddTask_Click(object sender, RoutedEventArgs e)
        {
            if (LessonsList.SelectedItem is not LessonResponse lesson) { MessageBox.Show("Сначала выберите урок."); return; }
            var order = (TasksList.ItemsSource as IEnumerable<TaskResponse>)?.Select(x => x.Order).DefaultIfEmpty(0).Max() + 1 ?? 1;
            try
            {
                var item = await _api.PostAsync<TaskAuthoringRequest, TaskResponse>("/api/tasks/", new TaskAuthoringRequest { LessonId = lesson.Id, Title = "Новое задание", Description = string.Empty, Instructions = string.Empty, StarterCode = string.Empty, Order = order });
                if (item is not null) await LoadLessonContentAsync(lesson, selectTaskId: item.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void SaveTask_Click(object sender, RoutedEventArgs e)
        {
            if (LessonsList.SelectedItem is not LessonResponse lesson) return;
            if (string.IsNullOrWhiteSpace(TaskTitleBox.Text) || string.IsNullOrWhiteSpace(TaskDescriptionBox.Text) || !int.TryParse(TaskOrderBox.Text, out var order) || order < 1)
            { MessageBox.Show("Укажите название, условие и положительный номер порядка."); return; }
            var request = new TaskAuthoringRequest { LessonId = lesson.Id, Title = TaskTitleBox.Text.Trim(), Description = TaskDescriptionBox.Text.Trim(), Instructions = TaskInstructionsBox.Text.Trim(), StarterCode = TaskStarterCodeBox.Text, Order = order };
            try
            {
                var item = _task is null
                    ? await _api.PostAsync<TaskAuthoringRequest, TaskResponse>("/api/tasks/", request)
                    : await _api.PutAsync<TaskAuthoringRequest, TaskResponse>($"/api/tasks/{_task.Id}/update", request);
                if (item is not null) await LoadLessonContentAsync(lesson, selectTaskId: item.Id);
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void DeleteTask_Click(object sender, RoutedEventArgs e)
        {
            if (_task is null) return;
            if (MessageBox.Show("Удалить задание и его GameLevel?", "Удаление задания", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
            var lesson = LessonsList.SelectedItem as LessonResponse;
            try { await _api.DeleteAsync<ActionMessageResponse>($"/api/tasks/{_task.Id}/delete"); if (lesson is not null) await LoadLessonContentAsync(lesson); }
            catch (SessionExpiredException) { }
            catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.Conflict)
            { MessageBox.Show("У задания есть AI-история обучения. Оно сохранено и не может быть удалено.", "Удаление невозможно", MessageBoxButton.OK, MessageBoxImage.Information); }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void SaveGameLevel_Click(object sender, RoutedEventArgs e)
        {
            if (_task is null) return;
            if (!int.TryParse(GameWidthBox.Text, out var width) || width < 1 || !int.TryParse(GameHeightBox.Text, out var height) || height < 1)
            { MessageBox.Show("Ширина и высота должны быть положительными целыми числами."); return; }
            try
            {
                using var entitiesDoc = JsonDocument.Parse(GameEntitiesBox.Text);
                using var mechanicsDoc = JsonDocument.Parse(GameMechanicsBox.Text);
                if (entitiesDoc.RootElement.ValueKind != JsonValueKind.Array || mechanicsDoc.RootElement.ValueKind != JsonValueKind.Object)
                { MessageBox.Show("Entities должен быть JSON-массивом, а Mechanics — JSON-объектом."); return; }
                var entities = JsonSerializer.Deserialize<List<Dictionary<string, object?>>>(GameEntitiesBox.Text) ?? new();
                var mechanics = JsonSerializer.Deserialize<Dictionary<string, object?>>(GameMechanicsBox.Text) ?? new();
                var request = new GameLevelAuthoringRequest { TaskId = _task.Id, Width = width, Height = height, Entities = entities, Mechanics = mechanics };
                _gameLevel = _gameLevel is null
                    ? await _api.PostAsync<GameLevelAuthoringRequest, GameLevelAuthoringResponse>("/api/game-levels/", request)
                    : await _api.PutAsync<GameLevelAuthoringRequest, GameLevelAuthoringResponse>($"/api/game-levels/{_gameLevel.Id}", request);
                if (_gameLevel is not null) await SetTaskEditorAsync(_task);
            }
            catch (SessionExpiredException) { }
            catch (JsonException) { MessageBox.Show("Проверьте JSON в Entities и Mechanics.", "Ошибка формата", MessageBoxButton.OK, MessageBoxImage.Information); }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void DeleteGameLevel_Click(object sender, RoutedEventArgs e)
        {
            if (_gameLevel is null || _task is null) return;
            if (MessageBox.Show("Удалить игровой уровень задания?", "Удаление GameLevel", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
            try { await _api.DeleteAsync<ActionMessageResponse>($"/api/game-levels/{_gameLevel.Id}"); await SetTaskEditorAsync(_task); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Submit_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) return;
            if (MessageBox.Show("Отправить курс на модерацию? После отправки редактирование автором будет заблокировано.", "Модерация курса", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
            try { _course = await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{_courseId}/submit-for-review"); await LoadCourseAsync(); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Reset_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) return;
            if (MessageBox.Show("Вернуть курс в Draft, чтобы внести исправления?", "Редактирование курса", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
            try
            {
                _course = await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{_courseId}/reset-to-draft");
                await LoadCourseAsync();
            }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Archive_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) return;
            if (MessageBox.Show("Архивировать опубликованный курс?", "Архивирование", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes) return;
            try { _course = await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{_courseId}/archive"); await LoadCourseAsync(); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private async void Delete_Click(object sender, RoutedEventArgs e)
        {
            if (_courseId is null) return;
            if (MessageBox.Show("Удалить курс и его учебные материалы?", "Удаление курса", MessageBoxButton.YesNo, MessageBoxImage.Warning) != MessageBoxResult.Yes) return;
            try
            {
                await _api.DeleteAsync<ActionMessageResponse>($"/api/courses/{_courseId}/delete");
                Back_Click(sender, e);
            }
            catch (SessionExpiredException) { }
            catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.Conflict)
            {
                var detail = AuthoringErrorFormatter.Format(ex);
                if (IsPrivileged && _course?.Status == "Published" && MessageBox.Show(detail + " Архивировать курс?", "Удаление невозможно", MessageBoxButton.YesNo, MessageBoxImage.Information) == MessageBoxResult.Yes)
                    await Archive_ClickAfterConflictAsync();
                else if (_course?.Status == "Archived")
                    MessageBox.Show("Курс уже архивирован, но содержит историю обучения и не может быть удалён.", "Удаление невозможно", MessageBoxButton.OK, MessageBoxImage.Information);
                else
                    MessageBox.Show(detail + " Попросите модератора архивировать опубликованный курс.", "Удаление невозможно", MessageBoxButton.OK, MessageBoxImage.Information);
            }
            catch (Exception ex) { ShowError(ex); }
        }

        private async Task Archive_ClickAfterConflictAsync()
        {
            try { _course = await _api.PostAsync<CourseAuthoringResponse>($"/api/courses/{_courseId}/archive"); await LoadCourseAsync(); }
            catch (SessionExpiredException) { }
            catch (Exception ex) { ShowError(ex); }
        }

        private void Back_Click(object sender, RoutedEventArgs e)
        {
            if (Window.GetWindow(this) is MainCapriWindow window)
                window.NavigateTo(new MyCoursesPage(_user, _api, _session));
        }

        private void TellSaveCourseFirst() => MessageBox.Show("Сначала сохраните информацию о курсе.", "Курс ещё не создан", MessageBoxButton.OK, MessageBoxImage.Information);

        private static void ShowError(Exception ex) => MessageBox.Show(
            AuthoringErrorFormatter.Format(ex), "Ошибка", MessageBoxButton.OK, MessageBoxImage.Error);
    }
}
