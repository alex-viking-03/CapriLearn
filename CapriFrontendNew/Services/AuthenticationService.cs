using CapriFrontendNew.Models.Authentication;

namespace CapriFrontendNew.Services
{
    public class AuthenticationService
    {
        private readonly ApiClient _apiClient;

        public AuthenticationService(ApiClient apiClient)
        {
            _apiClient = apiClient;
        }

        public async Task<AuthResponse?> RegisterAsync(RegisterRequest request)
        {
            return await _apiClient.PostAsync<RegisterRequest, AuthResponse>("api/auth/register", request, includeBearer: false);
        }

        public async Task<AuthResponse?> LoginAsync(LoginRequest request)
        {
            return await _apiClient.PostAsync<LoginRequest, AuthResponse>("api/auth/login", request, includeBearer: false);
        }
    }
}
