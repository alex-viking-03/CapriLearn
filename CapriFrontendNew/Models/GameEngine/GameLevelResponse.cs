namespace CapriFrontendNew.Models.GameEngine
{
    public class GameLevelResponse
    {
        public int Width { get; set; }
        public int Height { get; set; }

        public List<GameEntityResponse> Entities { get; set; } = new();
        public GameMechanicsResponse Mechanics { get; set; } = new();
    }

    public class GameMechanicsResponse
    {
        public bool CollectItems { get; set; } = true;

        public bool ExitRequiresAllItems { get; set; } = true;

        public bool WallCollision { get; set; } = true;

        public bool RequireCompletion { get; set; } = true;
    }
}
