using CapriGameEngine.Core.Actions;
using CapriGameEngine.Core.DTO;
using CapriGameEngine.Core.Enums;
using CapriGameEngine.Core.Factories;
using CapriGameEngine.Core.World;
using System.Text.Json;

var jsonOptions = new JsonSerializerOptions
{
    PropertyNameCaseInsensitive = true
};


try
{
    string json = Console.In.ReadToEnd();

    if (string.IsNullOrWhiteSpace(json))
    {
        throw new FormatException("No game data received.");
    }

    using JsonDocument document = JsonDocument.Parse(json);
    JsonElement root = document.RootElement;

    GameLevelConfig config = JsonSerializer.Deserialize<GameLevelConfig>(
        root.GetProperty("level").GetRawText(),
        jsonOptions) ?? throw new FormatException("Invalid level configuration");

    string commandsJson = root.GetProperty("commands").GetRawText();

    var (map, world, player) = GameLevelFactory.Create(config);

    List<GameAction> actions = GameCommandParser.Parse(commandsJson, player.Id);
    var executor = new GameActionExecutor(world, map);

    List<GameActionResult> history = executor.ExecuteSequenceWithHistory(actions);
    bool success = history.Count > 0 &&
                   history.All(action => action.IsSuccess);

    var response = new
    {
        isSuccess = success,
        status = world.Status.ToString(),
        position = new
        {
            x = player.Position.X,
            y = player.Position.Y
        },

        entities = world.GetEntities(),
        history
    };

    Console.WriteLine(JsonSerializer.Serialize(response, jsonOptions));
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex.Message);

    Console.WriteLine(JsonSerializer.Serialize(new
    {
        success = false,
        error = ex.Message
    }, jsonOptions));

    Environment.ExitCode = 1;
}