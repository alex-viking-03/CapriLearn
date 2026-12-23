using System.Net;
using System.Net.Http;
using System.Text.Json;

namespace CapriFrontendNew.Services
{
    internal static class AuthoringErrorFormatter
    {
        public static string Format(Exception exception)
        {
            if (exception is HttpRequestException http)
            {
                var detail = ReadDetail(http.Message);
                return http.StatusCode switch
                {
                    HttpStatusCode.Unauthorized => "Сессия истекла. Войдите в Capri снова.",
                    HttpStatusCode.BadRequest => detail ?? "Проверьте заполненные данные и повторите попытку.",
                    HttpStatusCode.Forbidden => "У вас нет прав для этого действия.",
                    HttpStatusCode.NotFound => "Курс или его элемент больше не найден. Обновите страницу.",
                    HttpStatusCode.Conflict => detail ?? "Действие конфликтует с текущим состоянием курса.",
                    (HttpStatusCode)422 => detail ?? "Проверьте обязательные поля и формат данных.",
                    null => "Не удалось связаться с Capri Backend. Проверьте подключение и повторите попытку.",
                    _ => detail ?? "Операция не выполнена. Попробуйте ещё раз."
                };
            }

            return "Не удалось выполнить операцию. Попробуйте ещё раз.";
        }

        private static string? ReadDetail(string body)
        {
            try
            {
                using var document = JsonDocument.Parse(body);
                if (!document.RootElement.TryGetProperty("detail", out var detail))
                    return null;

                if (detail.ValueKind == JsonValueKind.String)
                    return detail.GetString();

                if (detail.ValueKind == JsonValueKind.Array)
                {
                    var messages = detail.EnumerateArray()
                        .Select(item => item.TryGetProperty("msg", out var message)
                            ? message.GetString()
                            : null)
                        .Where(message => !string.IsNullOrWhiteSpace(message));
                    var combined = string.Join(" ", messages);
                    return string.IsNullOrWhiteSpace(combined) ? null : combined;
                }
            }
            catch (JsonException)
            {
                // Non-JSON and stack traces are deliberately not shown to the user.
            }

            return null;
        }
    }
}
