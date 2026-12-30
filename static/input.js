const playerInput = {
    left: false,
    right: false,
    light: false,
    heavy: false,
    block: false
};

const keyMap = {
    KeyA: "left",
    KeyD: "right",
    KeyJ: "light",
    KeyK: "heavy",
    KeyS: "block"
};

// Keys pressed since the last tick, and keys to release on the next one.
const unsentPresses = new Set();
const pendingReleases = new Set();

// Call this once before sending each tick. A key that went down and up
// between two ticks then counts as pressed for one tick.
export function beginInputTick() {
    for (const action of pendingReleases) {
        if (!unsentPresses.has(action)) {
            playerInput[action] = false;
            pendingReleases.delete(action);
        }
    }

    unsentPresses.clear();
}

window.addEventListener("keydown", function(event) {
    const action = keyMap[event.code];
    if (action === undefined || hasModifier(event)) return;

    playerInput[action] = true;
    if (!event.repeat) unsentPresses.add(action);
    pendingReleases.delete(action);
});

window.addEventListener("keyup", function(event) {
    const action = keyMap[event.code];
    if (action === undefined) return;

    if (unsentPresses.has(action)) {
        pendingReleases.add(action);
    } else {
        playerInput[action] = false;
    }
});

window.addEventListener("blur", function() {
    for (const action in playerInput) {
        playerInput[action] = false;
    }

    unsentPresses.clear();
    pendingReleases.clear();
});

function hasModifier(event) {
    return event.ctrlKey || event.metaKey || event.altKey;
}

// macOS sends no keyup for a letter released while Cmd is down, so release
// every key when a shortcut starts.
window.addEventListener("keydown", function(event) {
    if (!hasModifier(event)) return;

    for (const action in playerInput) {
        playerInput[action] = false;
    }
});

export { playerInput };
