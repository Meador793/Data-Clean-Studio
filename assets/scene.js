// Hero: a cloud of messy data cells cleans itself into a table.
// Outliers (orange) and duplicates (grey) are pulled into a quarantine stack, like the app does.
import * as THREE from "./three.module.min.js";

const canvas = document.getElementById("scene");
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
} catch (e) {
  document.documentElement.classList.add("no-webgl");
  throw e;
}
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
scene.add(new THREE.HemisphereLight(0xffffff, 0x9fb5ab, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 1.4);
sun.position.set(3, 5, 6);
scene.add(sun);

const COLS = 28, ROWS = 20, N = COLS * ROWS;
const CW = 0.2, CH = 0.11, GAP = 0.025;
const rand = mulberry32(7);
const geom = new THREE.BoxGeometry(CW, CH, 0.05);
const mat = new THREE.MeshStandardMaterial({ roughness: 0.55, metalness: 0.05 });
const cells = new THREE.InstancedMesh(geom, mat, N);
cells.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
const group = new THREE.Group();
group.add(cells);
scene.add(group);

const verdigris = [0x2d6a5a, 0x3a7d6a, 0x24584b, 0x4b8f7b].map((c) => new THREE.Color(c));
const FLAG = new THREE.Color(0xd9541a), DUP = new THREE.Color(0x8b9a93), MESS = new THREE.Color(0x9aa9a2);
const tableW = COLS * (CW + GAP), tableH = ROWS * (CH + GAP);
const items = [];
let qCount = 0, cCount = 0, r = 0;
for (let i = 0; i < N; i++) {
  const roll = rand();
  const kind = roll < 0.045 ? "outlier" : roll < 0.075 ? "dup" : "clean";
  let target;
  if (kind === "clean") {   // clean cells pack into a complete table, row by row
    const k = cCount++;
    r = Math.floor(k / COLS);
    target = new THREE.Vector3((k % COLS) * (CW + GAP) - tableW / 2, tableH / 2 - r * (CH + GAP), 0);
  } else {                  // quarantine stack to the right of the table
    const q = qCount++;
    target = new THREE.Vector3(tableW / 2 + 0.35 + (q % 3) * (CW + GAP), tableH / 2 - Math.floor(q / 3) * (CH + GAP), 0);
  }
  const spread = kind === "outlier" ? 7 + rand() * 3 : 1.6 + rand() * 3.4;
  const dir = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize();
  const messy = dir.multiplyScalar(spread);
  const rot = new THREE.Quaternion().setFromEuler(new THREE.Euler(rand() * 6, rand() * 6, rand() * 6));
  const start = kind === "clean" ? verdigris[Math.floor(rand() * 4)].clone().lerp(MESS, 0.55) : kind === "outlier" ? FLAG : DUP;
  const end = kind === "clean" ? verdigris[Math.floor(rand() * 4)] : kind === "outlier" ? FLAG : DUP;
  // stagger: the table fills top row first, quarantine last
  const delay = kind === "clean" ? (r / ROWS) * 0.55 + rand() * 0.12 : 0.62 + rand() * 0.15;
  items.push({ messy, target, rot, start, end, delay });
}
cells.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);

const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), pos = new THREE.Vector3(), col = new THREE.Color();
const ONE = new THREE.Vector3(1, 1, 1), IDQ = new THREE.Quaternion();
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

function layout(p, time) {
  for (let i = 0; i < N; i++) {
    const it = items[i];
    const local = ease(Math.min(Math.max((p - it.delay * 0.55) / 0.45, 0), 1));
    pos.copy(it.messy).lerp(it.target, local);
    if (local < 1 && !reduced) pos.y += Math.sin(time * 0.9 + i) * 0.06 * (1 - local);   // drifting while messy
    q.copy(it.rot).slerp(IDQ, local);
    m4.compose(pos, q, ONE);
    cells.setMatrixAt(i, m4);
    col.copy(it.start).lerp(it.end, local);
    cells.setColorAt(i, col);
  }
  cells.instanceMatrix.needsUpdate = true;
  cells.instanceColor.needsUpdate = true;
}

function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  const wide = w / h > 1.1;
  // wide screens: table right of the headline; narrow: above the text
  group.position.set(wide ? 2.7 : -0.35, wide ? 0.1 : 3.9, 0);
  camera.position.set(0, 0, wide ? 14 : 30);
  baseY = wide ? 0.42 : 0.18;
  camera.lookAt(0, 0, 0);
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);

const DURATION = 3.6, HOLD = 0.7;
let baseY = 0.42;
resize();
let t0 = performance.now(), mx = 0, my = 0, visible = true;
addEventListener("pointermove", (e) => { mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5; });
document.getElementById("replay").addEventListener("click", () => { t0 = performance.now(); loop(); });
new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) loop(); }).observe(canvas);

let raf = 0;
function frame(now) {
  raf = 0;
  const time = (now - t0) / 1000;
  const p = reduced ? 1 : Math.min(Math.max((time - HOLD) / DURATION, 0), 1);
  layout(p, time);
  const tx = reduced ? -0.28 : -0.28 + my * 0.12, ty = reduced ? baseY : baseY + mx * 0.3;
  group.rotation.x += (tx - group.rotation.x) * 0.06;
  group.rotation.y += (ty - group.rotation.y) * 0.06;
  renderer.render(scene, camera);
  if (visible && !reduced) loop();
}
function loop() { if (!raf) raf = requestAnimationFrame(frame); }
group.rotation.set(-0.28, baseY, 0);
loop();

function mulberry32(a) {
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
