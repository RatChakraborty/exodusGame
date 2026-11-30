import * as THREE from "three";

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x101820);
const aspect = window.innerWidth / window.innerHeight;
const camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 100);

camera.position.set(0, 4, 18);
camera.lookAt(0, 1.5, 0);

const renderer = new THREE.WebGLRenderer({antialias: true});

renderer.setSize(window.innerWidth, window.innerHeight);

renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

document.getElementById("game-container").appendChild(renderer.domElement);

window.addEventListener("resize", function () {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();

    renderer.setSize(window.innerWidth,window.innerHeight);
});

const ambientLight = new THREE.AmbientLight(0xffffff, 1.0);

scene.add(ambientLight);

const directionalLight = new THREE.DirectionalLight(0xffffff, 2.5);

directionalLight.position.set(5, 8, 5);
scene.add(directionalLight);

const floorGeometry = new THREE.BoxGeometry(16, 0.2, 6);

const floorMaterial = new THREE.MeshStandardMaterial({color: 0x394652});

const floor = new THREE.Mesh(floorGeometry, floorMaterial);

floor.position.y = -0.1;

scene.add(floor);

function createFighterMesh(color) {
    const geometry = new THREE.BoxGeometry(0.6, 1.8, 0.6);

    const material = new THREE.MeshStandardMaterial({color: color});

    const body = new THREE.Mesh(geometry, material);
    body.position.y = 0.9;

    const fighter = new THREE.Group();
    fighter.add(body);

    return fighter;
}

const playerMesh = createFighterMesh(0x5599dd);
playerMesh.position.set(-3, 0, 0);
scene.add(playerMesh);

const enemyMesh = createFighterMesh(0xcc5544);
enemyMesh.position.set(3, 0, 0);
scene.add(enemyMesh);

function animate() {
    requestAnimationFrame(animate);
    renderer.render(scene, camera);
}

animate();