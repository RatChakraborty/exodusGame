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
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.2;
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
directionalLight.castShadow = true;
directionalLight.shadow.mapSize.set(2048, 2048);
directionalLight.shadow.camera.left = -16;
directionalLight.shadow.camera.right = 16;
directionalLight.shadow.camera.top = 12;
directionalLight.shadow.camera.bottom = -12;
directionalLight.shadow.camera.near = 0.5;
directionalLight.shadow.camera.far = 40;
directionalLight.shadow.normalBias = 0.02;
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
        character.root.traverse(function(child) {
            if (child.isMesh) {
                child.castShadow = true;
                child.receiveShadow = true;
            }
        });
        characters[character.name] = character;
        scene.add(character.root);
        character.root.visible = false;
    }
}

async function loadEnvironment() {
    const loader = new GLTFLoader();
    const basePath = "/static/assets/environments/";
    const arena = new THREE.Group();
    const models = {};

    async function loadModel(name) {
        if (!models[name]) {
            console.log("Loading model:", name);
            try {
                const gltf = await loader.loadAsync(
                    basePath + name + ".gltf"
                );
                models[name] = gltf.scene;
                console.log("Successfully loaded:", name);
            } catch (error) {
                throw new Error(
                    "Failed to load " + name + ": " + error.message
                );
            }
        }
        return models[name].clone(true);
    }

    async function placeModel(
        name,
        x,
        y,
        z,
        rotation = 0,
        scale = 1,
        alignTop = false
    ) {

        const model = await loadModel(name);
        const object = new THREE.Group();
        object.add(model);
        object.scale.setScalar(scale);
        object.rotation.y = rotation;
        object.updateMatrixWorld(true);
        const bounds = new THREE.Box3()
            .setFromObject(object);

        const center = bounds.getCenter(
            new THREE.Vector3()
        );

        object.position.set(
            x - center.x,
            y - (alignTop ? bounds.max.y : bounds.min.y),
            z - center.z
        );

        object.traverse(function(child) {

            if (child.isMesh) {

                child.castShadow = true;
                child.receiveShadow = true;
            }
        });

        arena.add(object);

        return object;
    }

    for (let x = -12; x <= 12; x += 4) {

        for (let z = -4; z <= 4; z += 4) {

            const name = z === 0
                ? "Platform_DarkPlates"
                : "Platform_Metal";

            await placeModel(
                name,
                x,
                0,
                z,
                0,
                1,
                true
            );
        }
    }

    for (let x = -12; x <= 12; x += 4) {

        const name = x % 8 === 0
            ? "WallAstra_Straight"
            : "WallAstra_Straight_Divided";

        await placeModel(
            name,
            x,
            0,
            -5.5,
            Math.PI / 2
        );
    }

    for (let x = -12; x <= 12; x += 8) {

        await placeModel(
            "Column_Pipes",
            x,
            0,
            -4.7
        );
    }

    await placeModel(
        "Door_DarkMetal",
        0,
        0,
        -4.5,
        0,
        0.85
    );

    for (const x of [-8, 8]) {

        await placeModel(
            "Prop_Computer",
            x,
            0,
            -3.7,
            0,
            0.9
        );
    }

    for (const x of [-10, -9, 9, 10]) {

        await placeModel(
            "Prop_Crate4",
            x,
            0,
            -3.2,
            Math.PI / 8,
            0.85
        );
    }

    for (let x = -12; x <= 12; x += 4) {
        await placeModel(
            "Prop_Light_Floor",
            x,
            0,
            -2.3
        );
    }

    for (const x of [-10, 0, 10]) {
        const light = new THREE.PointLight(0xff293f, 18,12);
        light.position.set(x, 3.5, -3.5);
        arena.add(light);
    }

    for (const x of [-8, 0, 8]) {

        const light = new THREE.PointLight(0x80bfff,20,14);
        light.position.set(x, 5, 1);
        arena.add(light);
    }

    scene.add(arena);
    floor.visible = false;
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

    let stage = "Initialization";

    try {
        showLoadingScreen();

        stage = "Loading characters";
        console.log(stage);

        await loadAllCharacters();

        stage = "Loading environment";
        console.log(stage);

        await loadEnvironment();

        stage = "Retrieving game state";
        console.log(stage);

        const state = await getGameState();

        stage = "Synchronizing game state";
        console.log(stage);

        synchronizeGame(state);

        latestGameState = null;
        assetsReady = true;

        stage = "Displaying start screen";
        console.log(stage);

        showStartScreen();

        console.log("Initialization successful");

    } catch (error) {

        assetsReady = false;

        console.error("Failed stage:", stage);
        console.error("Initialization error:", error);
        console.error(error.stack);

        showOverlay(
            "ERROR",
            stage + ": " + error.message,
            "RETRY",
            {
                theme: "error",
                eyebrow: "Initialization failure",
                hint: "See browser console for details"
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