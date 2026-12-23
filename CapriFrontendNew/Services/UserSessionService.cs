using CapriFrontendNew.Models.Authentication;
using System;

namespace CapriFrontendNew.Services
{
    public class UserSessionService
    {
        private readonly object _sync = new();
        private UserResponse? _currentUser;
        private string? _accessToken;

        public UserResponse? CurrentUser
        {
            get
            {
                lock (_sync)
                    return _currentUser;
            }
        }

        public string? AccessToken
        {
            get
            {
                lock (_sync)
                    return _accessToken;
            }
        }

        public bool IsAuthenticated => CurrentUser != null && !string.IsNullOrWhiteSpace(AccessToken);

        public void SignIn(AuthResponse response)
        {
            if (response == null)
                throw new ArgumentNullException(nameof(response));
            if (string.IsNullOrWhiteSpace(response.AccessToken))
                throw new ArgumentException("Authentication response has no access token.", nameof(response));

            lock (_sync)
            {
                _currentUser = response;
                _accessToken = response.AccessToken;
            }
        }

        public bool SignOut()
        {
            lock (_sync)
            {
                if (_currentUser == null && _accessToken == null)
                    return false;

                _currentUser = null;
                _accessToken = null;
                return true;
            }
        }
    }
}
