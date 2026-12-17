import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const META = window.ASSEMBLY_META;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf4f5f7);
const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 1, 5000);
camera.up.set(0, 0, 1);
const controls = new OrbitControls(camera, renderer.domElement);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8890a0, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 1.8); sun.position.set(200, -300, 500); scene.add(sun);
const fill = new THREE.DirectionalLight(0xffffff, 0.6); fill.position.set(-300, 200, 200); scene.add(fill);
const grid = new THREE.GridHelper(700, 35, 0xc9ccd3, 0xdfe1e6); grid.rotation.x = Math.PI / 2; scene.add(grid);

const bin = Uint8Array.from(atob(window.ASSEMBLY_GLB), c => c.charCodeAt(0));
new GLTFLoader().parse(bin.buffer, '', gltf => {
  const root = gltf.scene;
  // trimesh writes our z-up millimetre coordinates as-is; the camera uses z-up
  scene.add(root); root.updateMatrixWorld(true);
  const byName = {};
  root.traverse(o => { if (o.isMesh) { byName[o.name] = o;
    o.material = new THREE.MeshStandardMaterial({ color: o.material.color ?? 0xcccccc, vertexColors: !!o.geometry.attributes.color,
      roughness: 0.75, metalness: 0.05, transparent: (META.faded||[]).includes(o.name), opacity: (META.faded||[]).includes(o.name) ? 0.55 : 1 }); } });
  // pan and tilt pivots so the sliders move the real parts
  const hasJoints = !!META.tilt_parts;
  document.getElementById('joints').style.display = hasJoints ? '' : 'none';
  const pan = new THREE.Group(); scene.add(pan);
  const tilt = new THREE.Group(); tilt.position.set(0, 0, META.axis_z); pan.add(tilt); scene.updateMatrixWorld(true);
  (META.pan_parts||[]).forEach(n => byName[n] && pan.attach(byName[n]));
  (META.tilt_parts||[]).forEach(n => byName[n] && tilt.attach(byName[n]));
  const t0 = (META.tilt_shown||0) * Math.PI / 180;
  const ps = document.getElementById('pan'), ts = document.getElementById('tilt');
  const upd = () => { pan.rotation.z = ps.value * Math.PI / 180; tilt.rotation.x = ts.value * Math.PI / 180 - t0;
    document.getElementById('panv').textContent = ps.value + '°'; document.getElementById('tiltv').textContent = ts.value + '°'; };
  ps.oninput = ts.oninput = upd; upd();
  // views
  const views = META.views;
  const go = k => { const v = views[k]; controls.target.set(...v.target); camera.position.set(...v.eye); controls.update(); };
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => go(b.dataset.view));
  go('all');
  // click a part to name it
  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2(), label = document.getElementById('picked');
  renderer.domElement.addEventListener('click', e => {
    mouse.set(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1); ray.setFromCamera(mouse, camera);
    const hit = ray.intersectObjects(Object.values(byName), false)[0];
    label.textContent = hit ? ((META.labels||{})[hit.object.name] || (hit.object.userData.name || hit.object.name).replace(/^.*\//,'').replace(/^\d+_/,'').replace(/_/g,' ')) : 'Click a part to see what it is';
  });
  window.__ready = true; window.__go = go;
});
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); });
(function loop() { requestAnimationFrame(loop); renderer.render(scene, camera); })();
