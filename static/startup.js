// Runs before the module scripts. If one of them cannot load or throws before
// the start screen appears, replace the loading screen with the reason.

function hasWebGL2() {
    try {
        return document.createElement("canvas").getContext("webgl2") !== null;
    } catch (error) {
        return false;
    }
}

function showStartupError() {
    const overlay = document.getElementById("game-overlay");
    const button = document.getElementById("start-button");

    if (overlay === null || !overlay.classList.contains("theme-loading")) {
        return;
    }

    overlay.classList.replace("theme-loading", "theme-error");
    document.getElementById("overlay-eyebrow").textContent =
        "Initialization failure";
    document.getElementById("overlay-title").textContent = "ERROR";
    document.getElementById("overlay-message").textContent = hasWebGL2()
        ? "The game could not load. Check your internet connection and try again."
        : "This browser could not start WebGL 2, which the game needs. " +
          "Turn on hardware acceleration or try another browser.";

    button.textContent = "RETRY";
    button.disabled = false;
    button.addEventListener("click", function() {
        window.location.reload();
    });
}

// Failed script loads do not bubble, so listen in the capture phase. Ignore
// other elements because the page still works without its web fonts.
window.addEventListener("error", function(event) {
    if (event.target === window || event.target instanceof HTMLScriptElement) {
        showStartupError();
    }
}, true);
