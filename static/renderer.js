import * as THREE from "three";
import {playerInput} from "./input.js";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {updateCamera} from "./camera.js";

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
    showStartScreen,
    showLoadingScreen,
    resetCampaignRecords,
    startButton
} from "./hud.js";

import {
    loadCharacter,
    getAnimationState,
    playAnimation
} from "./animations.js";

const characters = {};

const CHARACTER_NAMES = [
    "Player",
    "Sentinel",
    "Overseer",
    "Scout"
];

let simulationRunning = false;
let startingGame = false;
let latestGameState = null;
let assetsReady = false;
let activeEnemy = null;
const clock = new THREE.Clock();
const TICK_INTERVAL = 1000 / 60;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x101820);
const aspect = window.innerWidth / window.innerHeight;
const camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 100);

camera.position.set(0, 3, 12);
camera.lookAt(0, 1.2, 0);

const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
document.getElementById("game-container").appendChild(renderer.domElement);
window.addEventListener("resize", function() {
    camera.aspect =window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();

    renderer.setSize(
        window.innerWidth,
        window.innerHeight
    );
});

const ambientLight = new THREE.AmbientLight(0x8899bb, 0.65);
scene.add(ambientLight);

const directionalLight = new THREE.DirectionalLight(0xffffff, 2.0);
directionalLight.position.set(5, 8, 5);
scene.add(directionalLight);
const emergencyLight = new THREE.PointLight(0xff2233, 30, 20);
emergencyLight.position.set(-6, 3, -3);
scene.add(emergencyLight);
const blueLight = new THREE.PointLight(0x2266ff, 30, 20);
blueLight.position.set(6, 3, -3);
scene.add(blueLight);
const floorGeometry = new THREE.BoxGeometry(16, 0.2, 6);
const floorMaterial = new THREE.MeshStandardMaterial({color: 0x394652});

const floor = new THREE.Mesh(floorGeometry,floorMaterial);

floor.position.y = -0.1;
scene.add(floor);

async function loadAllCharacters() {
    for (const name of CHARACTER_NAMES) {
        const character = await loadCharacter(name);
        characters[character.name] = character;
        scene.add(character.root);
        character.root.visible = false;
    }
}

async function loadEnvironment() {
    const loader = new GLTFLoader();
    const path ="/static/assets/environments/GeodesicDome.gltf";
    const gltf = await loader.loadAsync(path);
    const environment = gltf.scene;

    const scale = 5;
    const floorHeight = 1.4087367;

    environment.scale.setScalar(scale);
    environment.position.y = -floorHeight * scale;
    floor.visible = false;
    scene.add(environment);
}

function selectEnemy(name) {
    if (activeEnemy !== null) {
        activeEnemy.root.visible = false;
    }
    activeEnemy = characters[name];
    activeEnemy.root.visible = true;
}

function synchronizeFighter(character, fighterState) {
    character.root.position.set(
        fighterState.x,
        fighterState.y,
        fighterState.z
    );
    if (fighterState.facing === 1) {
        character.root.rotation.y = Math.PI / 2;
    } else {
        character.root.rotation.y = -Math.PI / 2;
    }
    const animationState =
        getAnimationState(fighterState);
    playAnimation(character, animationState);
}


function synchronizeGame(state) {
    latestGameState = state;
    const player = characters["Player"];
    player.root.visible = true;
    const enemyName = state.enemies[0].name;

    if (
        activeEnemy === null ||
        activeEnemy.name !== enemyName
    ) {
        selectEnemy(enemyName);
    }
    synchronizeFighter(player, state.player);
    synchronizeFighter(
        activeEnemy,
        state.enemies[0]
    );
    updateHUD(state);
}

function correctDeathPosition(character) {
    if (character.currentState !== "defeated") {
        return;
    }
    character.root.position.y = 0;
    character.root.updateMatrixWorld(true);
    character.model.traverse(function(child) {

        if (child.isSkinnedMesh) {
            child.skeleton.update();
            child.computeBoundingBox();
        }
    });
    const bounds = new THREE.Box3().setFromObject(
        character.model
    );
    if (bounds.min.y < 0) {

        character.root.position.y -= bounds.min.y;
    }
}

async function simulationLoop() {
    if (!simulationRunning) {
        return;
    }
    const startTime = performance.now();
    try {
        const gameState = await updateGame(playerInput);
        synchronizeGame(gameState);
        if (gameState.state !== "playing") {
            simulationRunning = false;
            startButton.disabled = true;
            setTimeout(function() {
                showGameOver(gameState);
                startButton.disabled = false;
            }, 1000);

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
        0,
        TICK_INTERVAL - elapsed
    );
    setTimeout(simulationLoop, delay);
}

async function handleOverlayAction() {

    if (simulationRunning || startingGame) {
        return;
    }
    if (!assetsReady) {
        window.location.reload();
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
        } else if (
            latestGameState !== null &&
            (
                latestGameState.state === "defeat" ||
                latestGameState.state === "draw"
            )
        ) {
            state = await restartLevel();
        } else {
            state = await resetGame();
            resetCampaignRecords();
        }
        synchronizeGame(state);
        hideOverlay();
        for (const key of Object.keys(playerInput)) {
            playerInput[key] = false;
        }

        simulationRunning = true;
        simulationLoop();

    } catch (error) {
        console.error(
            "Round initialization error:",
            error
        );
        showOverlay(
            "ERROR",
            "Unable to initialize the round.",
            "RETRY",
            {
                theme: "error",
                eyebrow: "Connection failure"
            }
        );
    } finally {
        startingGame = false;
        startButton.disabled = false;
    }
}

async function initializeGame() {

    startButton.disabled = true;
    assetsReady = false;

    try {

        showLoadingScreen();

        await loadAllCharacters();

        await loadEnvironment();

        const state = await getGameState();

        synchronizeGame(state);

        latestGameState = null;
        assetsReady = true;

        showStartScreen();

    } catch (error) {

        console.error("Initialization error:", error);

        showOverlay(
            "ERROR",
            "Unable to load the station assets or game state.",
            "RETRY",
            {
                theme: "error",
                eyebrow: "Initialization failure",
                hint: "Check your connection and asset files"
            }
        );

    } finally {

        startButton.disabled = false;
    }
}

function animate() {
    requestAnimationFrame(animate);
    const delta = Math.min(
        clock.getDelta(),
        0.1
    );
    for (const character of Object.values(characters)) {
        if (character.root.visible) {
            character.mixer.update(delta);
            correctDeathPosition(character);
        }
    }
    if (characters["Player"] && activeEnemy) {

        updateCamera(
            camera,
            characters["Player"],
            activeEnemy,
            delta
        );
    }

    renderer.render(scene, camera);
}

startButton.addEventListener("click",handleOverlayAction);
animate();
initializeGame();