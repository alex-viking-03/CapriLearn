namespace CapriGameEngine.Core.Actions
{
    public abstract class GameAction
    {
        public int EntityId { get; }
        protected GameAction(int entityId)
        {
            EntityId = entityId;
        }
    }
}
