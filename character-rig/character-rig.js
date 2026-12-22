import * as THREE from './node_modules/three/build/three.module.js';
import { GLTFLoader } from './node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from './node_modules/three/examples/jsm/controls/OrbitControls.js';

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x10142a);

const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.1, 100);
camera.position.set(5.8, 6.2, 12);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 4.8, 0);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xbfd1ff, 0x252033, 2.2));
const key = new THREE.DirectionalLight(0xfff1d2, 3.0);
key.position.set(5, 10, 8);
scene.add(key);

const ground = new THREE.Mesh(
  new THREE.CircleGeometry(6, 48),
  new THREE.MeshStandardMaterial({ color: 0x1b2040, roughness: 1 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.15;
scene.add(ground);

let mixer;
let activeAction;
const loader = new GLTFLoader();
loader.load('./character.glb', (gltf) => {
  scene.add(gltf.scene);
  gltf.scene.position.y = 0.05;
  mixer = new THREE.AnimationMixer(gltf.scene);
  window.characterClips = gltf.animations;
  playAnimation('Idle', true);
}, undefined, (error) => {
  console.error(error);
  document.body.insertAdjacentHTML('afterbegin', '<p style="position:fixed;z-index:5;left:240px;top:20px">Erro ao carregar character.glb</p>');
});

function playAnimation(name, loop = true) {
  if (!mixer) return;
  const clip = window.characterClips?.find((item) => item.name === name);
  if (!clip) return;
  if (activeAction) activeAction.fadeOut(0.2);
  activeAction = mixer.clipAction(clip);
  activeAction.reset().fadeIn(0.2).setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce).play();
}

document.querySelectorAll('[data-animation]').forEach((button) => {
  button.addEventListener('click', () => playAnimation(button.dataset.animation));
});

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const delta = clock.getDelta();
  if (mixer) mixer.update(delta);
  controls.update();
  renderer.render(scene, camera);
}
animate();

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
