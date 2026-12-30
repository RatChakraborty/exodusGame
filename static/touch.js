// On-screen buttons for touch devices. Each button sends the same key events
// as the keyboard, so input.js handles both.

const BUTTON_GROUPS = [
    [
        {code: "KeyA", text: "◀", label: "Move left"},
        {code: "KeyD", text: "▶", label: "Move right"}
    ],
    [
        {code: "KeyS", text: "BLOCK", label: "Block"},
        {code: "KeyJ", text: "LIGHT", label: "Light attack"},
        {code: "KeyK", text: "HEAVY", label: "Heavy attack"}
    ]
];

function sendKey(type, code) {
    window.dispatchEvent(new KeyboardEvent(type, {code: code}));
}

function createButton(config) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "touch-button";
    button.textContent = config.text;
    button.setAttribute("aria-label", config.label);

    button.addEventListener("pointerdown", function(event) {
        event.preventDefault();

        // Send the release here even if the finger slides off the button.
        button.setPointerCapture(event.pointerId);
        sendKey("keydown", config.code);
    });

    // Fires after pointerup and pointercancel.
    button.addEventListener("lostpointercapture", function() {
        sendKey("keyup", config.code);
    });

    button.addEventListener("contextmenu", function(event) {
        event.preventDefault();
    });

    return button;
}

const controls = document.createElement("div");
controls.id = "touch-controls";

for (const group of BUTTON_GROUPS) {
    const element = document.createElement("div");
    element.className = "touch-group";
    element.append(...group.map(createButton));
    controls.appendChild(element);
}

document.body.appendChild(controls);
