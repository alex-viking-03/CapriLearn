using System.Text.Json.Serialization;

namespace CapriFrontendNew.Models.GameEngine
{
    public class GameEntityResponse
    {
        public int Id { get; set; }
        public string Type { get; set; } = string.Empty;
        public int X { get; set; }
        public int Y { get; set; }
        public bool IsActive { get; set; } = true;
    }
}
