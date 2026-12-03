import * as THREE from "three";

import {playerInput} from "./input.js";

import {
    getGameState,
    updateGame,
    resetGame,
    restartLevel,
    advanceLevel
} from "./api.js";

import {
    updateHUD,
    hideOverlay,
    showOverlay,
    showGameOver,
    startButton
} from "./hud.js";

const VISUAL_COLORS = {
    player: 0x5599dd,
    enemy: 0xcc5544,
    light: 0xffdd55,
    heavy: 0xff8833,
    block: 0x33bbff,
    hit: 0xff2222,
    defeated: 0x555555
};

const HIT_FLASH_DURATION = 150;

const TICK_INTERVAL = 1000 / 60;
let simulationRunning = false;
let startingGame = false;
let latestGameState = null;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x101820);
const aspect = window.innerWidth / window.innerHeight;
const camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 100);
camera.position.set(0, 4, 18);
camera.lookAt(0, 1.5, 0);

const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.setSize(window.innerWidth,window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
document.getElementById("game-container").appendChild(renderer.domElement);
window.addEventListener("resize", function() {

    camera.aspect =
        window.innerWidth / window.innerHeight;

    camera.updateProjectionMatrix();

    renderer.setSize(
        window.innerWidth,
        window.innerHeight
    );
});

const ambientLight = new THREE.AmbientLight(0xffffff, 1.0);
scene.add(ambientLight);
const directionalLight = new THREE.DirectionalLight(0xffffff, 2.5);
directionalLight.position.set(5, 8, 5);
scene.add(directionalLight);

const floorGeometry = new THREE.BoxGeometry(16, 0.2, 6);
const floorMaterial = new THREE.MeshStandardMaterial({color: 0x394652});
const floor = new THREE.Mesh(floorGeometry,floorMaterial);

floor.position.y = -0.1;
scene.add(floor);

function createFighterMesh(color) {
    const geometry = new THREE.BoxGeometry(0.6, 1.8, 0.6);

    const material = new THREE.MeshStandardMaterial({color: color});

    const body = new THREE.Mesh(geometry, material);
    body.position.y = 0.9;
    const fighter = new THREE.Group();
    fighter.add(body);

    fighter.userData = {
        baseColor: color,
        previousHealth: null,
        hitFlashUntil: 0
    };

    return fighter;
}

const playerMesh = createFighterMesh(VISUAL_COLORS.player);
playerMesh.position.set(-3, 0, 0);
scene.add(playerMesh);


const enemyMesh = createFighterMesh(VISUAL_COLORS.enemy);
enemyMesh.position.set(3, 0, 0);
scene.add(enemyMesh);


function getFighterColor(mesh, fighterState) {
    const visual = mesh.userData;

    if (fighterState.health <= 0) {
        return VISUAL_COLORS.defeated;
    }

    if (performance.now() < visual.hitFlashUntil) {
        return VISUAL_COLORS.hit;
    }

    if (fighterState.isBlocking) {
        return VISUAL_COLORS.block;
    }

    if (
        fighterState.attackPhase === "windup" &&
        fighterState.action === "heavy"
    ) {
        return VISUAL_COLORS.heavy;
    }

    if (
        fighterState.attackPhase === "windup" &&
        fighterState.action === "light"
    ) {
        return VISUAL_COLORS.light;
    }

    return visual.baseColor;
}


function updateFighterVisuals(mesh, fighterState) {
    const color = getFighterColor(mesh, fighterState);
    const body = mesh.children[0];
    body.material.color.setHex(color);
}

function detectDamage(mesh, fighterState) {
    const visual = mesh.userData;

    if (
        visual.previousHealth !== null &&
        fighterState.health < visual.previousHealth
    ) {
        visual.hitFlashUntil =
            performance.now() + HIT_FLASH_DURATION;
    }
    visual.previousHealth = fighterState.health;
}

function synchronizeFighter(mesh, fighterState) {
    const x = fighterState.x;
    const y = fighterState.y;
    const z = fighterState.z;
    mesh.position.set(x, y, z);
}

function synchronizeGame(state) {
    latestGameState = state;

    detectDamage(playerMesh, state.player);
    detectDamage(enemyMesh, state.enemies[0]);

    synchronizeFighter(playerMesh, state.player);
    synchronizeFighter(enemyMesh,state.enemies[0]);
    updateHUD(state);
}


async function simulationLoop() {
    if (!simulationRunning) return;
    const startTime = performance.now();
    try {
        const gameState = await updateGame(playerInput);
        synchronizeGame(gameState);
        if (gameState.state !== "playing") {
            simulationRunning = false;
            showGameOver(gameState);
            return;
        }

    } catch (error) {
        console.error("Simulation error:", error);
        simulationRunning = false;
        showOverlay(
            "ERROR",
            "Unable to update the game.",
            "RETRY"
        );
        return;
    }

    const elapsed = performance.now() - startTime;
    const delay = Math.max(
        0, TICK_INTERVAL - elapsed
    );
    setTimeout(simulationLoop, delay);
}

async function handleOverlayAction() {
    if (simulationRunning || startingGame) {
        return;
    }

    startingGame = true;
    startButton.disabled = true;

    try {

        let state;

        if (
            latestGameState !== null &&
            latestGameState.state === "victory"
        ) {
            state = await advanceLevel();
        }

        else if (
            latestGameState !== null &&
            (
                latestGameState.state === "defeat" ||
                latestGameState.state === "draw"
            )
        ) {
            state = await restartLevel();
        }

        else {
            state = await resetGame();
        }

        for (const mesh of [playerMesh, enemyMesh]) {
            mesh.userData.previousHealth = null;
            mesh.userData.hitFlashUntil = 0;
        }

        synchronizeGame(state);

        hideOverlay();

        for (const key of Object.keys(playerInput)) {
            playerInput[key] = false;
        }

        simulationRunning = true;

        simulationLoop();

    } catch (error) {

        console.error("Round initialization error:", error);

        showOverlay(
            "ERROR",
            "Unable to initialize the round.",
            "RETRY"
        );

    } finally {

        startingGame = false;

        startButton.disabled = false;

    }
}

async function initializeGame() {
    startButton.disabled = true;
    try {

        const state = await getGameState();

        synchronizeGame(state);
        latestGameState = null;

        showOverlay(
            "EXODUS",
            "Prepare for combat.",
            "START GAME"
        );

    } catch (error) {

        console.error("Initialization error:", error);

        showOverlay(
            "ERROR",
            "Unable to retrieve the game state.",
            "RETRY"
        );

    } finally {

        startButton.disabled = false;
    }
}


function animate() {
    requestAnimationFrame(animate);

    if (latestGameState !== null) {
        updateFighterVisuals(playerMesh, latestGameState.player);
        updateFighterVisuals(enemyMesh, latestGameState.enemies[0]);
    }

    renderer.render(scene, camera);

}

startButton.addEventListener("click", handleOverlayAction);
animate();
initializeGame();