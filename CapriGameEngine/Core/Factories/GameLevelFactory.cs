using CapriGameEngine.Core.Enums;
using CapriGameEngine.Core.Entities;
using CapriGameEngine.Core.World;
using CapriGameEngine.Core.DTO;
using System.Reflection;

namespace CapriGameEngine.Core.Factories
{
    public class GameLevelFactory
    {
        public const int Width = 5;
        public const int Height = 5;

        public static (GameMap map, GameWorld world, GameEntity player) Create(GameLevelConfig configutarion)
        {
            var map = new GameMap(configutarion.Width, configutarion.Height);
            var world = new GameWorld(configutarion.Mechanics);

            GameEntity? player = null;
            int generatedId = 1;

            foreach(var entityConfig in configutarion.Entities)
            {
                EntityType type = Enum.Parse<EntityType>(
                    entityConfig.Type,
                    ignoreCase: true);

                int id;

                if (entityConfig.Id.HasValue && entityConfig.Id.Value > 0)
                {
                    id = entityConfig.Id.Value;
                }
                else
                {
                    id = generatedId++;
                }

                var entity = new GameEntity(
                    id,
                    new GridPosition(entityConfig.X, entityConfig.Y),
                    type);

                world.AddEntity(entity);

                if(type == EntityType.Player)
                {
                    if (player != null) 
                        throw new InvalidOperationException("Уровень не может содержать больше одного игрока");
                    player = entity;
                }
            }

            if (player == null)
            {
                throw new InvalidOperationException("На уровне отсутствует игрок");
            }

            return (map, world, player);
        }
    }
}
