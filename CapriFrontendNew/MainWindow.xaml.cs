using System.Windows;
using CapriFrontendNew.Services;
using CapriFrontendNew.Views.Authentication;
using CapriFrontendNew.Pages;
using CapriFrontendNew.Models.Authentication;
using System.Threading;

namespace CapriFrontendNew
{
    public partial class MainWindow : Window
    {
        private readonly UserSessionService _userSessionService = new UserSessionService();
        private readonly ApiClient _apiClient;
        private readonly AuthenticationService _authenticationService;
        private MainCapriWindow? _capriWindow;
        private int _returningToLogin;

        public MainWindow()
        {
            InitializeComponent();
            _apiClient = new ApiClient(_userSessionService);
            _authenticationService = new AuthenticationService(_apiClient);
            _apiClient.SessionExpired += ApiClient_SessionExpired;
            ShowLogin();
        }

        private void ShowLogin()
        {
            var loginView = new LoginView(_authenticationService, _userSessionService);

            loginView.RegisterRequired += (sender, args) =>
            {
                ShowRegister();
            };

            AuthContent.Content = loginView;

            loginView.LoginSucceeded += (sender, user) =>
            {
                if (user is null)
                    return;

                OpenCapriWindow(user);
            };
        }

        private void ShowRegister()
        {
            var registerView = new RegisterView(_authenticationService, _userSessionService);

            registerView.LoginRequired += (sender, args) =>
            {
                ShowLogin();
            };

            registerView.RegistrationSucceeded += (sender, user) =>
            {
                OpenCapriWindow(user);
            };

            AuthContent.Content = registerView;
        }

        private void OpenCapriWindow(UserResponse user)
        {
            Interlocked.Exchange(ref _returningToLogin, 0);
            _capriWindow = new MainCapriWindow(user, _apiClient, _userSessionService);
            Application.Current.MainWindow = _capriWindow;
            Hide();
            _capriWindow.Show();
        }

        private void ApiClient_SessionExpired(object? sender, EventArgs e)
        {
            if (Interlocked.Exchange(ref _returningToLogin, 1) != 0)
                return;

            Dispatcher.BeginInvoke(new Action(() =>
            {
                _capriWindow?.Close();
                _capriWindow = null;
                Application.Current.MainWindow = this;
                ShowLogin();
                Show();
                Activate();
            }));
        }

        private void Exit_Click(object sender, RoutedEventArgs e)
        {
            _userSessionService.SignOut();
            Application.Current.Shutdown();
        }
    }
}
