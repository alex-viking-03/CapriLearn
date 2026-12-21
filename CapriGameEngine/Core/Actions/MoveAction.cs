using CapriGameEngine.Core.Enums;

namespace CapriGameEngine.Core.Actions
{
    public class MoveAction : GameAction
    {
        public Direction Direction {  get; }

        public MoveAction(int entityId, Direction direction) : base(entityId)
        {
            Direction = direction;
        }
    }
}
