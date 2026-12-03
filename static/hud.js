const playerHealthFill = document.getElementById("player-health-fill");
const playerHealthText = document.getElementById("player-health-text");
const enemyHealthFill = document.getElementById("enemy-health-fill");
const enemyHealthText = document.getElementById("enemy-health-text");
const enemyName = document.getElementById("enemy-name");
const roundTimer = document.getElementById("round-timer");
const levelText = document.getElementById("level-text");
const gameOverlay = document.getElementById("game-overlay");
const overlayTitle = document.getElementById("overlay-title");
const overlayMessage = document.getElementById("overlay-message");
const startButton = document.getElementById("start-button");

function updateHealthBar(fill, text, fighterState) {
    const { health, maxHealth } = fighterState;

    const clampedHealth = Math.max(0, Math.min(health, maxHealth));
    const percentage = (clampedHealth / maxHealth) * 100;

    fill.style.width = percentage + "%";

    text.textContent =
        Math.ceil(clampedHealth) + " / " + maxHealth + " HP";
}

function updateHUD(state) {
    updateHealthBar(
        playerHealthFill,
        playerHealthText,
        state.player
    );

    updateHealthBar(
        enemyHealthFill,
        enemyHealthText,
        state.enemies[0]
    );

    enemyName.textContent = state.enemies[0].name;
    roundTimer.textContent = Math.ceil(state.remainingTime);
    levelText.textContent = "LEVEL " + state.level;
}

function hideOverlay() {
    gameOverlay.classList.add("hidden");
}


function showOverlay(title, message, buttonText) {
    overlayTitle.textContent = title;
    overlayMessage.textContent = message;
    startButton.textContent = buttonText;
    gameOverlay.classList.remove("hidden");
}


function showGameOver(state) {

    const opponent = state.enemies[0].name;

    if (state.state === "victory") {

        showOverlay(
            "VICTORY",
            "You won the round against " + opponent + ".",
            "NEXT LEVEL"
        );
    }

    else if (state.state === "defeat") {

        showOverlay(
            "DEFEAT",
            "You were defeated by " + opponent + ".",
            "TRY AGAIN"
        );
    }

    else if (state.state === "draw") {

        showOverlay(
            "DRAW",
            "The round against " + opponent + " ended in a draw.",
            "REMATCH"
        );
    }

    else if (state.state === "campaign_complete") {

        showOverlay(
            "CAMPAIGN COMPLETE",
            "You defeated " + opponent + " and conquered all three levels.",
            "PLAY AGAIN"
        );
    }
}


export {
    updateHUD,
    hideOverlay,
    showOverlay,
    showGameOver,
    startButton
};