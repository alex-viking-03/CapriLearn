using CapriGameEngine.Core.Entities;
using CapriGameEngine.Core.Enums;
using CapriGameEngine.Core.World;

namespace CapriGameEngine.Core.Actions
{
    public class GameActionExecutor
    {
        private readonly GameWorld _world;
        private readonly GameMap _map;

        public GameActionExecutor(GameWorld world, GameMap map)
        {
            _world = world;
            _map = map;
        }

        public bool Execute(GameAction action)
        {
            if(_world.Status == GameStatus.Completed)
            {
                return false;
            }
            if (action is MoveAction moveAction)
            {
                return ExecuteMove(moveAction);
            }
            if(action is CollectAction collectAction)
            {
                return ExecuteCollect(collectAction);
            }
            return false;
        }

        private bool ExecuteMove(MoveAction action)
        {
            GameEntity? gameEntity = _world.GetEntityById(action.EntityId);

            if (gameEntity == null || !gameEntity.IsActive)
            {
                return false;
            }

            (int x, int y) = action.Direction switch
            {
                Direction.Up => (0, -1),
                Direction.Down => (0, 1),
                Direction.Left => (-1, 0),
                Direction.Right => (1, 0),
                _ => (0, 0)
            };

            GridPosition newPosition = gameEntity.Position.Move(x, y);

            if (!_map.IsInside(newPosition))
            {
                return false;
            }

            if (_world.IsBlocked(newPosition))
            {
                return false;
            }

            gameEntity.MoveTo(newPosition);

            _world.CheckLevelCompletion(gameEntity);

            return true;
        }

        private bool ExecuteCollect(CollectAction collectAction)
        {
            if (!_world.Mechanics.CollectItems)
                return false;

            GameEntity? player = _world.GetEntityById(collectAction.EntityId);

            if(player == null ||
               !player.IsActive ||
               player.Type != EntityType.Player)
            {
                return false;
            }

            GameEntity? item = _world.Entities.FirstOrDefault(entity =>
                               entity.IsActive &&
                               entity.Type == EntityType.Item &&
                               entity.Position.Equals(player.Position));

            if (item == null)
            {
                return false;
            }

            item.Deactivate();

            return true;
        }

        public bool ExecuteSequence(IEnumerable<GameAction> actions)
        {
            foreach(GameAction action in actions)
            {
                bool success = Execute(action);

                if (!success)
                {
                    return false;
                }

                else if(_world.Status == GameStatus.Completed)
                {
                    break;
                }
            }

            return true;
        }

        public List<GameActionResult> ExecuteSequenceWithHistory(IEnumerable<GameAction> actions)
        {
            var history = new List<GameActionResult>();
            foreach (GameAction action in actions)
            {
                GameEntity? gameEntity = _world.GetEntityById(action.EntityId);

                GridPosition from = gameEntity?.Position ?? default;
                bool success = Execute(action);

                gameEntity = _world.GetEntityById(action.EntityId);
                GridPosition to = gameEntity?.Position ?? default;
                history.Add(new GameActionResult
                {
                    EntityId = action.EntityId,
                    ActionType = action.GetType().Name,

                    From = from,
                    To = to,

                    IsSuccess = success
                });

                if (!success)
                {
                    break;
                }

                if (_world.Status == GameStatus.Completed)
                {
                    break;
                }
            }

            return history;
        }
    }
}
