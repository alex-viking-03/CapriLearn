using CapriGameEngine.Core.Enums;
using CapriGameEngine.Core.World;

namespace CapriGameEngine.Core.Entities
{
    public class GameEntity
    {
        public int Id { get; }
        public GridPosition Position {  get; private set; }
        public EntityType Type { get; }
        public bool IsActive {  get; private set; }

        public GameEntity(int id, GridPosition position, EntityType type)
        {
            Id = id;
            Type = type;
            Position = position;
            IsActive = true;
        }

        public void MoveTo(GridPosition position)
        {
            Position = position;
        }

        public void Deactivate()
        {
            IsActive = false;
        }
    }
}