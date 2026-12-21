using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.GameEngine
{
    public class GameActionResultResponse
    {
        public int EntityId { get; set; }
        public string ActionType { get; set; } = string.Empty;
        public GamePositionResponse From { get; set; } = new();
        public GamePositionResponse To { get; set; } = new();
        public bool Success { get; set; }
    }
}
