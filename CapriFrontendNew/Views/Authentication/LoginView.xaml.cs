using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Net.Http;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Views.Authentication
{
    public partial class LoginView : UserControl
    {
        private readonly AuthenticationService _authenticationService;
        public event EventHandler RegisterRequired;
        public event EventHandler<UserResponse> LoginSucceeded;
        private readonly UserSessionService _userSessionService;
        
        public LoginView(AuthenticationService authenticationService, UserSessionService userSessionService)
        {
            InitializeComponent();

            _authenticationService = authenticationService;
            _userSessionService = userSessionService;
        }

        private void RegisterButton_Click(object sender, RoutedEventArgs e)
        {
            RegisterRequired?.Invoke(this, EventArgs.Empty);
        }
        public async void EnterButton_Click(object sender, RoutedEventArgs e)
        {
            LoginRequest request = new LoginRequest
            {
                Email = EmailTB.Text,
                Password = PasswordPB.Password
            };

            try
            {
                var user = await _authenticationService.LoginAsync(request);

                if(user != null)
                {
                    _userSessionService.SignIn(user);
                    LoginSucceeded?.Invoke(this, user);
                }
            }
            catch(HttpRequestException ex)
            {
                MessageBox.Show($"Ошибка входа: {ex.Message}");
            }
            catch(Exception ex)
            {
                MessageBox.Show($"Error: {ex.Message}");
            }
        }
    }
}
