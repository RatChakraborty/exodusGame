async function getGameState() {
    const response = await fetch("/api/state");

    if (!response.ok) {
        throw new Error("Failed to retrieve game state");
    }

    return await response.json();
}

async function restartLevel() {
    const response = await fetch("/api/restart", {method: "POST"});

    if (!response.ok) {
        throw new Error(`Restart failed: ${response.status} ${response.statusText}`);
    }

    return await response.json();
}


async function advanceLevel() {
    const response = await fetch("/api/next-level", {method: "POST"});

    if (!response.ok) {
        throw new Error(`Advance failed: ${response.status} ${response.statusText}`);
    }

    return await response.json();
}

async function updateGame(playerInput) {
    const response = await fetch("/api/update", {
        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify(playerInput)
    });

    if (!response.ok) {
        throw new Error("Failed to update game");
    }

    return await response.json();
}


async function resetGame() {
    const response = await fetch("/api/reset", {method: "POST"});
    if (!response.ok) {
        throw new Error(`Reset failed: ${response.status} ${response.statusText}`);
    }

    return await response.json();
}

export async function loadDemoLevel(level) {
    const response = await fetch("/api/demo-level", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            level: level
        })
    });

    if (!response.ok) {
        throw new Error(
            "Unable to load demo level: " + response.status
        );
    }
    return await response.json();
}

export {getGameState,updateGame,resetGame,restartLevel,advanceLevel};



