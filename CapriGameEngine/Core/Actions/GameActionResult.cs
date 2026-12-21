using CapriGameEngine.Core.World;
using System.Text.Json.Serialization;

namespace CapriGameEngine.Core.Actions
{
    public class GameActionResult
    {
        public int EntityId { get; set; }
        public string ActionType { get; set; } = string.Empty;

        public GridPosition From { get; set; }
        public GridPosition To { get; set; }

        [JsonPropertyName("success")]
        public bool IsSuccess { get; set; }
    }
}
