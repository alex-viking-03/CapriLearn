using CapriGameEngine.Core.Enums;

namespace CapriGameEngine.Core.DTO
{
    public class GameEntityDTO
    {
        public int Id {  get; set; }
        public string Type { get; set; } = string.Empty;
        public int X { get; set; }
        public int Y { get; set; }
        public bool IsActive { get; set; }
    }
}
