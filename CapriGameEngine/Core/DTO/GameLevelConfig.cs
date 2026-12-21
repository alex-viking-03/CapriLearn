using System;
using System.Collections.Generic;
using System.Text;

namespace CapriGameEngine.Core.DTO
{
    public class GameLevelConfig
    {
        public int Width { get; set; }
        public int Height { get; set; }
        public GameMechanicsConfig Mechanics { get; set; } = new();

        public List<GameEntityConfig> Entities { get; set; } = new();
    }

    public class GameEntityConfig
    {
        public int? Id { get; set; }

        public int X { get; set; }
        public int Y { get; set; }

        public string Type { get; set; } = string.Empty;
    }

    public class GameMechanicsConfig
    {
        public bool CollectItems { get; set; } = true;

        public bool ExitRequiresAllItems { get; set; } = true;

        public bool WallCollision { get; set; } = true;
    }
}
