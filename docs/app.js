import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const DATA = window.FAN_STUDIO_DATA;
if (!DATA || !Array.isArray(DATA.fans)) {
  throw new Error("Missing window.FAN_STUDIO_DATA. Ensure data/fan_data.js is loaded.");
}

const FANS = DATA.fans;
const OEM_FAN = FANS.find((f) => f.is_oem) || FANS[0];
const PRESETS = DATA.meta.resistance_presets || [];
const MOTOR_LIMIT_W = DATA.meta.oem_specs_2000.power_w || 1.68;

const state = {
  selectedId: "turbo_mixedflow",
  viewMode: "3d", // "3d" | "render"
  renderKey: "assembly",
  spin: true,
  showShroud: true,
  showGhost: false,
  wireframe: false,
  targetRpm: 2000,
  resistanceK: 0.00045,
  motorCap: true,
};

// ---------------- Physics / Affinity Law Helpers ----------------
function evaluateFanAt(fan, targetRpm, resistanceK, motorCap) {
  const capRpm = fan.aero_2000.rpm_capped_2000;
  const effRpm = motorCap ? Math.min(targetRpm, capRpm) : targetRpm;
  const scale = effRpm / 2000.0;

  const scaledCurve = fan.aero_2000.pq_curve.map((pt) => ({
    q: pt.q * scale,
    dp: pt.dp * scale * scale,
    w: 0.28 + Math.max(0.0, pt.w - 0.28) * Math.pow(scale, 3),
  }));

  // Find intersection with deltaP_sys(Q) = resistanceK * Q^2
  let qOp = 0;
  let dpOp = 0;
  let wOp = scaledCurve[0]?.w || 0.28;

  for (let i = 0; i < scaledCurve.length - 1; i++) {
    const a = scaledCurve[i];
    const b = scaledCurve[i + 1];
    const fa = a.dp - resistanceK * a.q * a.q;
    const fb = b.dp - resistanceK * b.q * b.q;
    if (fa >= 0 && fb <= 0) {
      const denom = fa - fb;
      const t = denom > 1e-9 ? fa / denom : 0;
      qOp = a.q + t * (b.q - a.q);
      dpOp = a.dp + t * (b.dp - a.dp);
      wOp = a.w + t * (b.w - a.w);
      break;
    }
  }
  if (qOp === 0 && scaledCurve.length > 0) {
    const last = scaledCurve[scaledCurve.length - 1];
    qOp = last.q;
    dpOp = Math.max(0, last.dp);
    wOp = last.w;
  }

  const dba = fan.aero_2000.est_dba_2000 + 50.0 * Math.log10(Math.max(scale, 0.2));
  const bpf = (fan.blade_count * effRpm) / 60.0;

  return {
    effRpm: Math.round(effRpm),
    isCapped: motorCap && effRpm < targetRpm,
    qMax: fan.aero_2000.q_max_m3h * scale,
    dpMax: fan.aero_2000.dp_max_mmh2o * scale * scale,
    qOp,
    dpOp,
    wOp,
    dba,
    bpf,
    curve: scaledCurve,
  };
}

function formatPctDelta(val, base) {
  if (!base || Math.abs(base) < 1e-9) return "0.0%";
  const pct = ((val - base) / base) * 100.0;
  const sign = pct >= 0 ? "+" : "";
  return `${sign}${pct.toFixed(1)}%`;
}

// ---------------- Three.js 3D Viewer ----------------
const canvas = document.getElementById("threeCanvas");
const loaderOverlay = document.getElementById("loaderOverlay");
const corsBanner = document.getElementById("corsFallbackBanner");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(36, 16 / 10, 0.05, 30);
camera.position.set(1.25, 1.35, 1.45);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.target.set(0, 0.14, 0);
controls.update();

scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 1.35));
const keyLight = new THREE.DirectionalLight(0xfff7ed, 2.2);
keyLight.position.set(2.5, 4.0, 2.5);
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight(0x38bdf8, 1.5);
rimLight.position.set(-2.5, 2.0, -2.5);
scene.add(rimLight);

const fillLight = new THREE.DirectionalLight(0xffffff, 0.9);
fillLight.position.set(0.0, -2.0, 2.0);
scene.add(fillLight);

const polarGrid = new THREE.PolarGridHelper(0.65, 12, 5, 64, 0x334155, 0x1e293b);
polarGrid.position.y = -0.005;
scene.add(polarGrid);

const rotorRoot = new THREE.Group();
const staticRoot = new THREE.Group();
const ghostRoot = new THREE.Group();
scene.add(rotorRoot);
scene.add(staticRoot);
scene.add(ghostRoot);

const gltfLoader = new GLTFLoader();
const modelCache = new Map();
let loadToken = 0;

function loadGlbCached(url) {
  if (modelCache.has(url)) {
    return Promise.resolve(modelCache.get(url).clone(true));
  }
  return new Promise((resolve, reject) => {
    gltfLoader.load(
      url,
      (gltf) => {
        modelCache.set(url, gltf.scene);
        resolve(gltf.scene.clone(true));
      },
      undefined,
      (err) => reject(err)
    );
  });
}

function applyMaterialMode(root, { wireframe = false, ghost = false } = {}) {
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    obj.material = obj.material.clone();
    obj.material.wireframe = wireframe;
    if (ghost) {
      obj.material.color = new THREE.Color(0xd97745);
      obj.material.transparent = true;
      obj.material.opacity = 0.28;
      obj.material.depthWrite = false;
    } else if (obj.material.transparent) {
      obj.material.depthWrite = false;
    }
  });
}

function resizeThree() {
  const wrap = document.getElementById("stage3dWrap");
  if (!wrap) return;
  const w = wrap.clientWidth || 640;
  const h = wrap.clientHeight || 480;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resizeThree);
resizeThree();

async function refresh3DScene() {
  const fan = FANS.find((f) => f.id === state.selectedId);
  if (!fan) return;

  const token = ++loadToken;
  loaderOverlay.classList.remove("hidden");
  corsBanner.hidden = true;

  rotorRoot.clear();
  staticRoot.clear();
  ghostRoot.clear();
  rotorRoot.rotation.y = 0;

  try {
    const rotorScene = await loadGlbCached(fan.glb);
    if (token !== loadToken) return;
    applyMaterialMode(rotorScene, { wireframe: state.wireframe });
    rotorRoot.add(rotorScene);

    if (fan.shroud_glb && state.showShroud) {
      const shroudScene = await loadGlbCached(fan.shroud_glb);
      if (token !== loadToken) return;
      applyMaterialMode(shroudScene, { wireframe: state.wireframe });
      staticRoot.add(shroudScene);
    }

    if (state.showGhost && !fan.is_oem) {
      const ghostScene = await loadGlbCached(OEM_FAN.glb);
      if (token !== loadToken) return;
      applyMaterialMode(ghostScene, { wireframe: state.wireframe, ghost: true });
      ghostRoot.add(ghostScene);
    }
    loaderOverlay.classList.add("hidden");
  } catch (err) {
    console.warn("3D GLB load failed:", err);
    loaderOverlay.classList.add("hidden");
    corsBanner.hidden = false;
  }
}

let lastTime = performance.now();
function animateThree(now) {
  requestAnimationFrame(animateThree);
  const dt = Math.min(0.05, (now - lastTime) / 1000.0);
  lastTime = now;

  if (state.viewMode === "3d" && state.spin) {
    const fan = FANS.find((f) => f.id === state.selectedId);
    const evalRes = fan ? evaluateFanAt(fan, state.targetRpm, state.resistanceK, state.motorCap) : { effRpm: state.targetRpm };
    // Smooth slow-motion rotation CCW viewed from +Y inlet (+rotation.y in right-handed Y-up)
    const visualRadPerSec = (evalRes.effRpm / 2000.0) * 3.2;
    rotorRoot.rotation.y += visualRadPerSec * dt;
    if (state.showGhost) {
      ghostRoot.rotation.y = rotorRoot.rotation.y;
    }
  }
  controls.update();
  renderer.render(scene, camera);
}
requestAnimationFrame(animateThree);

// ---------------- Chart.js Setup ----------------
Chart.defaults.color = "#93a4bd";
Chart.defaults.borderColor = "rgba(37, 50, 71, 0.7)";
Chart.defaults.font.family = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';

const pqChart = new Chart(document.getElementById("pqChart"), {
  type: "scatter",
  data: { datasets: [] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    showLine: true,
    plugins: {
      legend: { position: "bottom", labels: { boxWidth: 12, padding: 12 } },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.x.toFixed(1)} m³/h @ ${ctx.parsed.y.toFixed(2)} mmH₂O`,
        },
      },
    },
    scales: {
      x: { type: "linear", min: 0, title: { display: true, text: "Airflow (m³/h)" } },
      y: { type: "linear", min: 0, title: { display: true, text: "Static Pressure (mm H₂O)" } },
    },
  },
});

const deltaChart = new Chart(document.getElementById("deltaChart"), {
  type: "bar",
  data: { labels: [], datasets: [] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { position: "bottom", labels: { boxWidth: 12, padding: 12 } },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y >= 0 ? "+" : ""}${ctx.parsed.y.toFixed(1)}%`,
        },
      },
    },
    scales: {
      y: { title: { display: true, text: "% Change vs Original OEM Noctua" } },
    },
  },
});

function buildGeometryCharts() {
  const radii = OEM_FAN.geometry.radial_r_mm;
  new Chart(document.getElementById("pitchChart"), {
    type: "line",
    data: {
      labels: radii,
      datasets: FANS.map((f) => ({
        label: f.short_name,
        data: f.geometry.radial_pitch_deg,
        borderColor: f.color,
        backgroundColor: f.color,
        borderWidth: f.is_oem ? 3 : 2,
        borderDash: f.is_oem ? [6, 4] : [],
        tension: 0.25,
        pointRadius: 2.5,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom", labels: { boxWidth: 12, padding: 10 } } },
      scales: {
        x: { title: { display: true, text: "Radius r (mm)" } },
        y: { title: { display: true, text: "Pitch Angle β (°)" }, min: 15, max: 62 },
      },
    },
  });

  new Chart(document.getElementById("solidityChart"), {
    type: "line",
    data: {
      labels: radii,
      datasets: FANS.map((f) => ({
        label: f.short_name,
        data: f.geometry.radial_solidity,
        borderColor: f.color,
        backgroundColor: f.color,
        borderWidth: f.is_oem ? 3 : 2,
        borderDash: f.is_oem ? [6, 4] : [],
        tension: 0.25,
        pointRadius: 2.5,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom", labels: { boxWidth: 12, padding: 10 } } },
      scales: {
        x: { title: { display: true, text: "Radius r (mm)" } },
        y: { title: { display: true, text: "Blade Solidity σ" }, min: 0.2 },
      },
    },
  });
}

// ---------------- UI Synchronization ----------------
function updateInspector(evalMap) {
  const fan = FANS.find((f) => f.id === state.selectedId);
  const res = evalMap.get(fan.id);
  const oemRes = evalMap.get(OEM_FAN.id);
  const g = fan.geometry;

  document.getElementById("inspBadge").textContent = fan.is_oem ? "OEM Baseline" : "Custom Parametric CAD";
  document.getElementById("inspTitle").textContent = fan.name;
  document.getElementById("inspArch").textContent = fan.architecture;

  document.getElementById("kpiFlow").textContent = `${res.qOp.toFixed(1)} m³/h`;
  const flowEl = document.getElementById("kpiFlowDelta");
  flowEl.textContent = fan.is_oem
    ? `${(res.qOp * 0.5886).toFixed(1)} CFM (Baseline)`
    : `${formatPctDelta(res.qOp, oemRes.qOp)} vs OEM (${(res.qOp * 0.5886).toFixed(1)} CFM)`;
  flowEl.className = `kpi-delta ${fan.is_oem ? "" : res.qOp >= oemRes.qOp ? "delta-pos" : "delta-neg"}`;

  document.getElementById("kpiPress").textContent = `${res.dpOp.toFixed(2)} mmH₂O`;
  const pressEl = document.getElementById("kpiPressDelta");
  pressEl.textContent = fan.is_oem ? `Qmax ${res.qMax.toFixed(1)} m³/h` : `${formatPctDelta(res.dpOp, oemRes.dpOp)} vs OEM`;
  pressEl.className = `kpi-delta ${fan.is_oem ? "" : res.dpOp >= oemRes.dpOp ? "delta-pos" : "delta-neg"}`;

  document.getElementById("kpiRpm").textContent = `${res.effRpm} RPM`;
  const pwrEl = document.getElementById("kpiPower");
  pwrEl.textContent = res.isCapped
    ? `Motor-capped @ ${MOTOR_LIMIT_W} W (wanted ${state.targetRpm})`
    : `Est. ${res.wOp.toFixed(2)} W (${formatPctDelta(res.wOp, oemRes.wOp)} vs OEM)`;
  pwrEl.className = `kpi-delta ${res.isCapped ? "delta-warn" : ""}`;

  document.getElementById("kpiNoise").textContent = `~${res.dba.toFixed(1)} dB(A)`;
  const diffDb = res.dba - oemRes.dba;
  const noiseSign = diffDb >= 0 ? "+" : "";
  document.getElementById("kpiBpf").textContent = `${fan.is_oem ? "Baseline" : `${noiseSign}${diffDb.toFixed(1)} dB`} · BPF ${res.bpf.toFixed(0)} Hz`;

  document.getElementById("specBlades").textContent = `${fan.blade_label} (${fan.blade_count} total)`;
  document.getElementById("specMass").textContent = `${g.mass_g.toFixed(1)} g (${g.volume_cm3.toFixed(1)} cm³)`;
  document.getElementById("specInertia").textContent = `${g.inertia_g_cm2.toFixed(1)} g·cm²`;
  document.getElementById("specHeight").textContent = `${g.height_mm.toFixed(2)} mm (${g.z_min_mm.toFixed(2)}..${g.z_max_mm.toFixed(2)})`;
  document.getElementById("specArea").textContent = `${g.blade_area_cm2.toFixed(1)} cm²`;
  document.getElementById("specClear").textContent = `${fan.clearance_mm.toFixed(2)} mm tip radial`;

  const gcd = fan.aero_2000.strut_gcd;
  document.getElementById("specHarmonic").textContent =
    gcd === 1 ? "Coprime vs 4 struts (low tone)" : `Shares factor ${gcd} with 4 struts`;
  document.getElementById("inspNotes").textContent = fan.print_notes;

  // Shroud toggle visibility
  const shroudBtn = document.getElementById("shroudToggleBtn");
  shroudBtn.hidden = !fan.shroud_glb;
  const ghostBtn = document.getElementById("ghostToggleBtn");
  ghostBtn.hidden = fan.is_oem;

  // Render view buttons
  const renderControls = document.getElementById("renderViewControls");
  renderControls.innerHTML = "";
  const keys = Object.keys(fan.renders || {});
  if (!keys.includes(state.renderKey)) {
    state.renderKey = keys.includes("assembly") ? "assembly" : keys[0];
  }
  keys.forEach((k) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `ctrl-btn ${state.renderKey === k ? "active" : ""}`;
    btn.textContent = k.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase());
    btn.addEventListener("click", () => {
      state.renderKey = k;
      document.getElementById("renderPreviewImg").src = fan.renders[k];
      [...renderControls.children].forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
    renderControls.appendChild(btn);
  });
  if (state.renderKey && fan.renders[state.renderKey]) {
    document.getElementById("renderPreviewImg").src = fan.renders[state.renderKey];
  }
}

function updateChartsAndTable() {
  const evalMap = new Map();
  FANS.forEach((f) => evalMap.set(f.id, evaluateFanAt(f, state.targetRpm, state.resistanceK, state.motorCap)));

  // 1. P-Q Chart + System Resistance Curve
  let maxQAll = 110;
  evalMap.forEach((r) => {
    if (r.qMax > maxQAll) maxQAll = r.qMax;
  });

  const sysPts = [];
  for (let i = 0; i <= 24; i++) {
    const q = (maxQAll * 1.05 * i) / 24;
    sysPts.push({ x: q, y: state.resistanceK * q * q });
  }

  const pqDatasets = FANS.map((f) => {
    const r = evalMap.get(f.id);
    const isSel = f.id === state.selectedId;
    return {
      label: `${f.short_name}${r.isCapped ? ` (${r.effRpm})` : ""}`,
      data: r.curve.map((p) => ({ x: p.q, y: p.dp })),
      borderColor: f.color,
      backgroundColor: f.color,
      borderWidth: isSel ? 3.5 : f.is_oem ? 2.5 : 1.8,
      borderDash: f.is_oem ? [6, 4] : [],
      pointRadius: (ctx) => (ctx.dataIndex === 0 ? 3 : 0),
      tension: 0.25,
    };
  });

  pqDatasets.push({
    label: "System Resistance Curve",
    data: sysPts,
    borderColor: "#94a3b8",
    backgroundColor: "#94a3b8",
    borderWidth: 1.8,
    borderDash: [4, 4],
    pointRadius: 0,
  });

  pqDatasets.push({
    label: "Operating Points",
    data: FANS.map((f) => {
      const r = evalMap.get(f.id);
      return { x: r.qOp, y: r.dpOp };
    }),
    showLine: false,
    pointRadius: 6,
    pointHoverRadius: 8,
    borderColor: "#0b0f17",
    borderWidth: 1.5,
    backgroundColor: FANS.map((f) => f.color),
  });

  pqChart.data.datasets = pqDatasets;
  pqChart.update("none");

  // 2. Delta vs OEM Bar Chart
  const customFans = FANS.filter((f) => !f.is_oem);
  const oemRes = evalMap.get(OEM_FAN.id);
  deltaChart.data.labels = customFans.map((f) => f.short_name);
  deltaChart.data.datasets = [
    {
      label: "Op Airflow %",
      data: customFans.map((f) => ((evalMap.get(f.id).qOp - oemRes.qOp) / oemRes.qOp) * 100),
      backgroundColor: "#38bdf8",
    },
    {
      label: "Op Static Pressure %",
      data: customFans.map((f) => ((evalMap.get(f.id).dpOp - oemRes.dpOp) / Math.max(oemRes.dpOp, 1e-4)) * 100),
      backgroundColor: "#34d399",
    },
    {
      label: "Power Draw %",
      data: customFans.map((f) => ((evalMap.get(f.id).wOp - oemRes.wOp) / oemRes.wOp) * 100),
      backgroundColor: "#fbbf24",
    },
  ];
  deltaChart.update("none");

  // 3. Matrix Table
  const tbody = document.getElementById("matrixBody");
  tbody.innerHTML = "";
  const activePreset = PRESETS.find((p) => Math.abs(p.k - state.resistanceK) < 1e-6);
  document.getElementById("matrixSub").textContent = `${state.targetRpm} RPM · ${activePreset ? activePreset.label : `k=${state.resistanceK.toFixed(5)}`}`;

  FANS.forEach((f) => {
    const r = evalMap.get(f.id);
    const tr = document.createElement("tr");
    if (f.id === state.selectedId) tr.classList.add("active-row");
    tr.innerHTML = `
      <td><span class="dot" style="background:${f.color}"></span> <strong>${f.short_name}</strong></td>
      <td>${f.blade_label}</td>
      <td>${f.geometry.mass_g.toFixed(1)}</td>
      <td>${f.geometry.height_mm.toFixed(2)}</td>
      <td>${f.geometry.inertia_g_cm2.toFixed(1)}</td>
      <td>${r.qMax.toFixed(1)}</td>
      <td>${r.dpMax.toFixed(2)}</td>
      <td><strong>${r.qOp.toFixed(1)}</strong></td>
      <td><strong>${r.dpOp.toFixed(2)}</strong></td>
      <td class="${r.isCapped ? "delta-warn" : ""}">${r.effRpm}</td>
      <td>${r.wOp.toFixed(2)}</td>
      <td>~${r.dba.toFixed(1)}</td>
    `;
    tr.addEventListener("click", () => selectFan(f.id));
    tbody.appendChild(tr);
  });

  updateInspector(evalMap);
}

function selectFan(fanId) {
  state.selectedId = fanId;
  document.querySelectorAll(".fan-pill").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === fanId);
  });
  updateChartsAndTable();
  refresh3DScene();
}

function initUI() {
  // Fan pills
  const pillGroup = document.getElementById("fanPills");
  FANS.forEach((f) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `fan-pill ${f.id === state.selectedId ? "active" : ""}`;
    btn.dataset.id = f.id;
    btn.innerHTML = `<span class="dot" style="background:${f.color}"></span>${f.short_name}`;
    btn.addEventListener("click", () => selectFan(f.id));
    pillGroup.appendChild(btn);
  });

  // View mode buttons
  const mode3dBtn = document.getElementById("mode3dBtn");
  const modeRenderBtn = document.getElementById("modeRenderBtn");
  const setMode = (mode) => {
    state.viewMode = mode;
    mode3dBtn.classList.toggle("active", mode === "3d");
    modeRenderBtn.classList.toggle("active", mode === "render");
    document.getElementById("stage3dWrap").hidden = mode !== "3d";
    document.getElementById("viewer3dControls").hidden = mode !== "3d";
    document.getElementById("renderImgWrap").hidden = mode !== "render";
    document.getElementById("renderViewControls").hidden = mode !== "render";
    if (mode === "3d") resizeThree();
  };
  mode3dBtn.addEventListener("click", () => setMode("3d"));
  modeRenderBtn.addEventListener("click", () => setMode("render"));

  // 3D Toolbar buttons
  const spinBtn = document.getElementById("spinToggleBtn");
  spinBtn.addEventListener("click", () => {
    state.spin = !state.spin;
    spinBtn.classList.toggle("active", state.spin);
  });

  const shroudBtn = document.getElementById("shroudToggleBtn");
  shroudBtn.classList.toggle("active", state.showShroud);
  shroudBtn.addEventListener("click", () => {
    state.showShroud = !state.showShroud;
    shroudBtn.classList.toggle("active", state.showShroud);
    refresh3DScene();
  });

  const ghostBtn = document.getElementById("ghostToggleBtn");
  ghostBtn.addEventListener("click", () => {
    state.showGhost = !state.showGhost;
    ghostBtn.classList.toggle("active", state.showGhost);
    refresh3DScene();
  });

  const wireBtn = document.getElementById("wireToggleBtn");
  wireBtn.addEventListener("click", () => {
    state.wireframe = !state.wireframe;
    wireBtn.classList.toggle("active", state.wireframe);
    refresh3DScene();
  });

  document.getElementById("resetCamBtn").addEventListener("click", () => {
    camera.position.set(1.25, 1.35, 1.45);
    controls.target.set(0, 0.14, 0);
    controls.update();
  });

  // Sim sliders
  const rpmSlider = document.getElementById("rpmSlider");
  rpmSlider.addEventListener("input", () => {
    state.targetRpm = Number(rpmSlider.value);
    document.getElementById("rpmValLabel").textContent = `${state.targetRpm} RPM`;
    updateChartsAndTable();
  });

  const resSlider = document.getElementById("resSlider");
  const presetsWrap = document.getElementById("resPresets");
  const syncPresetUI = () => {
    const match = PRESETS.find((p) => Math.round(p.k * 100000) === Number(resSlider.value));
    document.getElementById("resValLabel").textContent = match ? match.label : `Custom (k=${state.resistanceK.toFixed(5)})`;
    [...presetsWrap.children].forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.kval) === Number(resSlider.value));
    });
  };
  PRESETS.forEach((p) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "preset-btn";
    b.dataset.kval = String(Math.round(p.k * 100000));
    b.textContent = p.label.split("/")[0].trim();
    b.addEventListener("click", () => {
      resSlider.value = b.dataset.kval;
      state.resistanceK = Number(resSlider.value) / 100000.0;
      syncPresetUI();
      updateChartsAndTable();
    });
    presetsWrap.appendChild(b);
  });
  resSlider.addEventListener("input", () => {
    state.resistanceK = Number(resSlider.value) / 100000.0;
    syncPresetUI();
    updateChartsAndTable();
  });
  syncPresetUI();

  document.getElementById("motorCapToggle").addEventListener("change", (e) => {
    state.motorCap = e.target.checked;
    updateChartsAndTable();
  });

  buildGeometryCharts();
  updateChartsAndTable();
  refresh3DScene();
}

initUI();
