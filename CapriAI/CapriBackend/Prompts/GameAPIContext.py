CAPRI_GAME_API_CONTEXT = {
    "functions": [
        {
            "name": "move",
            "arguments": {"direction": ["up", "down", "left", "right"]},
            "behavior": "Queues one orthogonal move by one grid cell.",
        },
        {
            "name": "collect",
            "arguments": {},
            "behavior": "Queues collection of an Item on the Player's current cell; requires CollectItems=true.",
        },
    ],
    "rules": [
        "Calls are queued in source order and executed by CapriGameEngine.",
        "A move outside the field or into a Wall when WallCollision=true fails and stops the sequence.",
        "collect fails and stops the sequence if collection is disabled or no Item is on the Player's cell.",
        "The Player completes a level by reaching Exit; when ExitRequiresAllItems=true, collect every Item first.",
        "No other student-facing game commands are provided.",
    ],
}
