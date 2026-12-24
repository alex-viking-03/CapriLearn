using CapriGameEngine.Core.Enums;
using System.Text.Json;

namespace CapriGameEngine.Core.Actions
{
    public static class GameCommandParser
    {
        public static List<GameAction> Parse(
            string json,
            int entityId
            )
        {
            using JsonDocument document = JsonDocument.Parse(json);

            if(document.RootElement.ValueKind != JsonValueKind.Array)
            {
                throw new FormatException("Commands must be an array");
            }

            var actions = new List<GameAction>();

            foreach(JsonElement command in document.RootElement.EnumerateArray())
            {
                string? type = command.GetProperty("type").GetString();

               switch (type)
                {
                    case "move":
                        string? directionValue = command.GetProperty("direction").GetString();

                        if (!Enum.TryParse(directionValue, true, out Direction direction) ||
                            !Enum.IsDefined(direction))
                        {
                            throw new FormatException($"Unknown direction: {directionValue}");
                        }

                        actions.Add(new MoveAction(entityId, direction));
                        break;

                    case "collect":
                        actions.Add(new CollectAction(entityId));
                        break;

                    default:
                        throw new NotSupportedException(
                            $"Unknown command: {type}");
                }

                
            }

            return actions;
        }
    }
}
