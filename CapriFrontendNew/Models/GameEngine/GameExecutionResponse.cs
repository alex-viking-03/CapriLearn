using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.GameEngine
{
    public class GameExecutionResponse
    {
        public bool IsSuccess { get; set; }
        public string Status { get; set; } = string.Empty;

        public GamePositionResponse Position { get; set; } = new();
        public List<GameEntityResponse> Entities { get; set; } = new();
        public List<GameActionResultResponse> History { get; set; } = new();
        public string Output { get; set; } = string.Empty;
        public string Stderr { get; set; } = string.Empty;

        public string? Error { get; set; }
    }
}
