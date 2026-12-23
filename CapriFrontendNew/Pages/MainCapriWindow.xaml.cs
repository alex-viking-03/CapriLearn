using CapriFrontendNew.Models.Authentication;
using CapriFrontendNew.Services;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class MainCapriWindow : Window
    {
        private readonly UserResponse _user;
        private readonly ApiClient _apiClient;
        private readonly UserSessionService _userSessionService;

        public MainCapriWindow(
            UserResponse user,
            ApiClient apiClient,
            UserSessionService userSessionService)
        {
            InitializeComponent();

            _user = user;
            _apiClient = apiClient;
            _userSessionService = userSessionService;

            MainFrame.Navigate(new MainHubPage(_user, _apiClient, _userSessionService));
        }

        public ApiClient ApiClient => _apiClient;
        public UserSessionService UserSessionService => _userSessionService;

        public void NavigateTo(Page page)
        {
            MainFrame.NavigationService.RemoveBackEntry();

            MainFrame.Navigate(page);

            while (MainFrame.NavigationService.CanGoBack)
            {
                MainFrame.NavigationService.RemoveBackEntry();
            }
        }
    }
}
