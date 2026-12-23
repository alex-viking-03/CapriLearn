using System;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Threading.Tasks;

namespace CapriFrontendNew.Services
{
    public sealed class SessionExpiredException : HttpRequestException
    {
        public SessionExpiredException(string message)
            : base(message, null, HttpStatusCode.Unauthorized)
        {
        }
    }

    public class ApiClient
    {
        private readonly HttpClient _httpClient;
        private readonly UserSessionService _userSessionService;

        public event EventHandler? SessionExpired;

        public ApiClient(UserSessionService userSessionService)
        {
            _userSessionService = userSessionService;
            _httpClient = new HttpClient
            {
                BaseAddress = new Uri("http://127.0.0.1:8000/")
            };
        }

        public async Task<TResponse?> GetAsync<TResponse>(string endpoint)
        {
            using var request = new HttpRequestMessage(HttpMethod.Get, endpoint);
            return await SendAsync<TResponse>(request, includeBearer: true);
        }

        public async Task<TResponse?> PostAsync<TRequest, TResponse>(
            string endpoint,
            TRequest data,
            bool includeBearer = true)
        {
            using var request = new HttpRequestMessage(HttpMethod.Post, endpoint)
            {
                Content = JsonContent.Create(data)
            };
            return await SendAsync<TResponse>(request, includeBearer);
        }

        public async Task<TResponse?> PostAsync<TResponse>(
            string endpoint,
            bool includeBearer = true)
        {
            using var request = new HttpRequestMessage(HttpMethod.Post, endpoint);
            return await SendAsync<TResponse>(request, includeBearer);
        }

        public async Task<TResponse?> PutAsync<TRequest, TResponse>(
            string endpoint,
            TRequest data,
            bool includeBearer = true)
        {
            using var request = new HttpRequestMessage(HttpMethod.Put, endpoint)
            {
                Content = JsonContent.Create(data)
            };
            return await SendAsync<TResponse>(request, includeBearer);
        }

        public async Task<TResponse?> DeleteAsync<TResponse>(
            string endpoint,
            bool includeBearer = true)
        {
            using var request = new HttpRequestMessage(HttpMethod.Delete, endpoint);
            return await SendAsync<TResponse>(request, includeBearer);
        }

        private async Task<TResponse?> SendAsync<TResponse>(
            HttpRequestMessage request,
            bool includeBearer)
        {
            string? accessToken = _userSessionService.AccessToken;
            if (includeBearer && !string.IsNullOrWhiteSpace(accessToken))
            {
                request.Headers.Authorization = new AuthenticationHeaderValue(
                    "Bearer",
                    accessToken);
            }

            using var response = await _httpClient.SendAsync(request);

            if (response.StatusCode == HttpStatusCode.Unauthorized &&
                includeBearer &&
                !string.IsNullOrWhiteSpace(accessToken))
            {
                if (_userSessionService.SignOut())
                    SessionExpired?.Invoke(this, EventArgs.Empty);

                var unauthorizedError = await response.Content.ReadAsStringAsync();
                throw new SessionExpiredException(unauthorizedError);
            }

            if (!response.IsSuccessStatusCode)
            {
                var error = await response.Content.ReadAsStringAsync();
                throw new HttpRequestException(error, null, response.StatusCode);
            }

            return await response.Content.ReadFromJsonAsync<TResponse>();
        }
    }
}
