using CapriGameEngine.Core.DTO;
using CapriGameEngine.Core.Entities;
using CapriGameEngine.Core.Enums;
using System.Reflection.Metadata.Ecma335;

namespace CapriGameEngine.Core.World
{
    public class GameWorld
    {
        private readonly List<GameEntity> _entities = new();
        public GameStatus Status { get; private set; } = GameStatus.Playing;
        public IReadOnlyList<GameEntity> Entities => _entities;
        private readonly GameMechanicsConfig _mechanics;
        public GameMechanicsConfig Mechanics => _mechanics;

        public GameWorld(GameMechanicsConfig mechanics)
        {
            _mechanics = mechanics;
        }

        public void AddEntity(GameEntity entity)
        {
            if(entity == null) throw new ArgumentNullException(nameof(entity));

            if (_entities.Any(existingEntity => existingEntity.Id == entity.Id)) throw new InvalidOperationException(
                $"Entity with ID {entity.Id} already exists");

            _entities.Add(entity);
        }

        public bool RemoveEntity(int id)
        {
            var entity = GetEntityById(id);

            if(entity == null)
            {
                return false;
            }

            return _entities.Remove(entity);
        }

        public GameEntity? GetEntityById(int id)
        {
            return _entities.FirstOrDefault(entity => entity.Id == id);
        }

        public bool IsPositionOccupied(GridPosition position)
        {
            return _entities.Any(entity => entity.IsActive && entity.Position.Equals(position));
        }

        public bool IsBlocked(GridPosition position)
        {
            if (!_mechanics.WallCollision)
                return false;

            return _entities.Any(entity =>
                entity.IsActive &&
                entity.Position.Equals(position) &&
                entity.Type == EntityType.Wall);
        }

        public void CheckLevelCompletion(GameEntity entity)
        {
            if (entity.Type != EntityType.Player)
                return;

            bool reachedExit = _entities.Any(e =>
                e.IsActive &&
                e.Type == EntityType.Exit &&
                e.Position.Equals(entity.Position));

            if (!reachedExit)
                return;

            bool hasRemainingItems = _entities.Any(e =>
                e.IsActive &&
                e.Type == EntityType.Item);

            if (_mechanics.ExitRequiresAllItems && hasRemainingItems)
                return;

            Status = GameStatus.Completed;
        }

        public void ResetLevel()
        {
            Status = GameStatus.Playing;
        }

        public List<GameEntityDTO> GetEntities()
        {
            return _entities.Select(entity => new GameEntityDTO
            {
                Id = entity.Id,
                Type = entity.Type.ToString(),
                X = entity.Position.X,
                Y = entity.Position.Y,
                IsActive = entity.IsActive
            }).ToList();
        }
    }
}
