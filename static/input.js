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

window.addEventListener("keydown", function(event) {
    const action = keyMap[event.code];
    if (action === undefined || hasModifier(event)) return;

    playerInput[action] = true;
    console.log(JSON.stringify(playerInput));
});

window.addEventListener("keyup", function(event) {
    const action = keyMap[event.code];
    if (action === undefined) return;

    playerInput[action] = false;
    console.log(JSON.stringify(playerInput));
});

window.addEventListener("blur", function() {
    for (const action in playerInput) {
        playerInput[action] = false;
    }

    console.log(JSON.stringify(playerInput));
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
