using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Net.Http;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages;

public partial class AdminUsersPage : Page
{
    private readonly UserResponse _currentUser;
    private readonly ApiClient _apiClient;
    private bool _loading;
    private bool _changingRole;

    public AdminUsersPage(UserResponse currentUser, ApiClient apiClient)
    {
        InitializeComponent();
        _currentUser = currentUser;
        _apiClient = apiClient;

        if (_currentUser.Role != "Admin")
        {
            Visibility = Visibility.Collapsed;
            return;
        }

        Loaded += async (_, _) => await LoadUsersAsync();
    }

    private async Task LoadUsersAsync()
    {
        if (_loading)
            return;

        _loading = true;
        ChangeRoleButton.IsEnabled = false;
        StatusText.Text = "Загружаем пользователей...";
        try
        {
            UsersList.ItemsSource = await _apiClient.GetAsync<List<UserResponse>>("/api/admin/users") ?? new();
            StatusText.Text = UsersList.Items.Count == 0 ? "Пользователи не найдены." : string.Empty;
            UpdateRoleAction();
        }
        catch (SessionExpiredException)
        {
            // ApiClient has already cleared the session and queued navigation to Login.
        }
        catch (Exception ex)
        {
            StatusText.Text = $"Не удалось загрузить пользователей: {ex.Message}";
        }
        finally
        {
            _loading = false;
        }
    }

    private void UsersList_SelectionChanged(object sender, SelectionChangedEventArgs e) => UpdateRoleAction();

    private void UpdateRoleAction()
    {
        if (UsersList.SelectedItem is not UserResponse selected || selected.Id == _currentUser.Id || _changingRole)
        {
            ChangeRoleButton.IsEnabled = false;
            return;
        }

        ChangeRoleButton.Content = selected.Role switch
        {
            "Student" => "Назначить модератором",
            "Moderator" => "Снять роль модератора",
            _ => "Роль нельзя изменить"
        };
        ChangeRoleButton.IsEnabled = selected.Role is "Student" or "Moderator";
    }

    private async void ChangeRoleButton_Click(object sender, RoutedEventArgs e)
    {
        if (UsersList.SelectedItem is not UserResponse selected ||
            selected.Id == _currentUser.Id ||
            selected.Role is not ("Student" or "Moderator"))
        {
            return;
        }

        string newRole = selected.Role == "Student" ? "Moderator" : "Student";
        string prompt = $"Изменить роль пользователя {selected.Username} с {selected.Role} на {newRole}?";
        if (MessageBox.Show(prompt, "Подтверждение изменения роли", MessageBoxButton.YesNo, MessageBoxImage.Question) != MessageBoxResult.Yes)
            return;

        _changingRole = true;
        ChangeRoleButton.IsEnabled = false;
        try
        {
            var updated = await _apiClient.PutAsync<object, UserResponse>(
                $"/api/admin/users/{selected.Id}/role",
                new { role = newRole });
            if (updated is null)
                throw new InvalidOperationException("Backend не вернул обновлённого пользователя.");

            StatusText.Text = $"Роль пользователя {updated.Username} изменена на {updated.Role}.";
            await LoadUsersAsync();
        }
        catch (SessionExpiredException)
        {
            // ApiClient has already cleared the session and queued navigation to Login.
        }
        catch (HttpRequestException ex)
        {
            StatusText.Text = $"Backend отклонил изменение роли: {ex.Message}";
            MessageBox.Show(StatusText.Text, "Не удалось изменить роль", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        catch (Exception ex)
        {
            StatusText.Text = $"Не удалось изменить роль: {ex.Message}";
            MessageBox.Show(StatusText.Text, "Ошибка", MessageBoxButton.OK, MessageBoxImage.Error);
        }
        finally
        {
            _changingRole = false;
            UpdateRoleAction();
        }
    }

    private async void RefreshButton_Click(object sender, RoutedEventArgs e) => await LoadUsersAsync();

    private void MainMenuButton_Click(object sender, RoutedEventArgs e)
    {
        if (Window.GetWindow(this) is MainCapriWindow window)
            window.NavigateTo(new MainHubPage(_currentUser, window.ApiClient, window.UserSessionService));
    }
}
