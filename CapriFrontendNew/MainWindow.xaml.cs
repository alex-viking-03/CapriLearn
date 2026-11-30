using System.Windows;
using CapriFrontendNew.Services;
using CapriFrontendNew.Views.Authentication;
using CapriFrontendNew.Pages;

namespace CapriFrontendNew
{
    public partial class MainWindow : Window
    {
        private readonly UserSessionService _userSessionService = new UserSessionService();

        public MainWindow()
        {
            InitializeComponent();
            ShowLogin();
        }

        private void ShowLogin()
        {
            var loginView = new LoginView(new ApiClient(), _userSessionService);

            loginView.RegisterRequired += (sender, args) =>
            {
                ShowRegister();
            };

            AuthContent.Content = loginView;

            loginView.LoginSucceeded += (sender, user) =>
            {
                if (user is null)
                    return;

                var capriWindow = new MainCapriWindow(user);

                Application.Current.MainWindow = capriWindow;

                capriWindow.Show();

                this.Close();
            };
        }

        private void ShowRegister()
        {
            var registerView = new RegisterView();

            registerView.LoginRequired += (sender, args) =>
            {
                ShowLogin();
            };

            AuthContent.Content = registerView;
        }

        private void Exit_Click(object sender, RoutedEventArgs e)
        {
            this.Close();
        }
    }
}