using CapriFrontendNew.Models.Authentication;
using System.Windows;
using System.Windows.Controls;

namespace CapriFrontendNew.Pages
{
    public partial class MainCapriWindow : Window
    {
        private readonly UserResponse _user;
        public MainCapriWindow(UserResponse user)
        {
            InitializeComponent();

            _user = user;

            MainFrame.Navigate(new MainHubPage(_user));
        }

        public void NavigateTo(Page page)
        {
            MainFrame.Navigate(page);
        }
    }
}
