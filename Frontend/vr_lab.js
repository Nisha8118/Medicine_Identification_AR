/* ============================================================================
   SECTION 27: IMMERSIVE VIRTUAL REALITY (WebXR + 3D FALLBACK) PHARMACEUTICAL LAB
   8 Connected Zones in One Cohesive Research Facility:
     1. atrium       – Central Rotunda & 5-Medicine Pedestal Pavilion + Grab/Inspect
     2. dissection   – Tablet Dissection, Layer Isolation & Exploded/Cross-Section
     3. molecules    – Walk-In Molecular Lab (Ball-Stick, Space-Fill, Wireframe)
     4. atomic       – Atomic Sanctuary (Nucleus + Electron Probability Cloud Shells)
     5. digestion    – Gastrointestinal Journey (Stomach -> Intestine -> Villi -> Blood)
     6. mechanism    – Mechanism of Action & Biological Target Theatre
     7. manufacturing– 6-Stage Pharmaceutical Manufacturing Bay (Educational)
     8. qc           – 7-Instrument Quality Control Testing Bench (Simulated)
   ============================================================================ */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { XRControllerModelFactory } from 'three/addons/webxr/XRControllerModelFactory.js';

const ALL_MEDS = ['Acemiz', 'Meftal 250 DT', 'Melecobalamine', 'Montair', 'Zincovit'];

const ZONES = [
    { id: 'atrium',        title: '1. Medicine Atrium',        short: 'Atrium',        pos: [0, 0, 2.8],     look: [0, 1.3, -1.6],   pad: [0, 0, 1.8],     color: 0x38bdf8 },
    { id: 'dissection',    title: '2. Tablet Dissection',      short: 'Dissection',    pos: [-8.5, 0, -2.5], look: [-10, 1.4, -5.5], pad: [-8.5, 0, -3.0], color: 0xf59e0b },
    { id: 'molecules',     title: '3. Molecular Room',         short: 'Molecules',     pos: [8.5, 0, -2.5],  look: [10, 1.5, -5.5],  pad: [8.5, 0, -3.0],  color: 0x22d3ee },
    { id: 'atomic',        title: '4. Atomic Sanctuary',       short: 'Atomic Cloud',  pos: [9.0, 0, 8.2],   look: [11, 1.5, 6.2],   pad: [9.0, 0, 7.6],   color: 0xa855f7 },
    { id: 'digestion',     title: '5. Digestion Journey',      short: 'Digestion',     pos: [-8.5, 0, 8.4],  look: [-10.5, 1.3, 6.2],pad: [-8.5, 0, 7.6],  color: 0x10b981 },
    { id: 'mechanism',     title: '6. Mechanism of Action',    short: 'Mechanism',     pos: [0, 0, -10.0],   look: [0, 1.5, -13.2],  pad: [0, 0, -10.6],   color: 0xec4899 },
    { id: 'manufacturing', title: '7. Manufacturing Bay',      short: 'Manufacturing', pos: [-9.2, 0, -10.2],look: [-11.5, 1.4,-13.5],pad: [-9.2, 0, -10.8],color: 0xf97316 },
    { id: 'qc',            title: '8. Quality Control Bench',  short: 'QC Bench',      pos: [9.2, 0, -10.2], look: [11.5, 1.4, -13.5],pad: [9.2, 0, -10.8], color: 0x14b8a6 },
];

const MED_ACCENTS = {
    'Acemiz': '#F39221',
    'Meftal 250 DT': '#EAB308',
    'Melecobalamine': '#B91C1C',
    'Montair': '#EC4899',
    'Zincovit': '#15803D',
};

const VR_ISOTOPE_META = {
    H:  { p: 1,  n: 0,  e: 1,  mass: '1.008 u',  cfg: '1s1' },
    C:  { p: 6,  n: 6,  e: 6,  mass: '12.011 u', cfg: '1s2 2s2 2p2' },
    N:  { p: 7,  n: 7,  e: 7,  mass: '14.007 u', cfg: '1s2 2s2 2p3' },
    O:  { p: 8,  n: 8,  e: 8,  mass: '15.999 u', cfg: '1s2 2s2 2p4' },
    F:  { p: 9,  n: 10, e: 9,  mass: '18.998 u', cfg: '1s2 2s2 2p5' },
    P:  { p: 15, n: 16, e: 15, mass: '30.974 u', cfg: '[Ne] 3s2 3p3' },
    S:  { p: 16, n: 16, e: 16, mass: '32.06 u',  cfg: '[Ne] 3s2 3p4' },
    Cl: { p: 17, n: 18, e: 17, mass: '35.45 u',  cfg: '[Ne] 3s2 3p5' },
    Co: { p: 27, n: 32, e: 24, mass: '58.933 u', cfg: '[Ar] 3d6 (Co3+)' },
};

const vrState = {
    initialized: false,
    active: false,
    xrSession: null,
    vrSupported: false,
    supportReason: 'Checking WebXR support…',
    med: 'Acemiz',
    zone: 'atrium',
    twinAll: null,
    molCache: {},
    medMode: 'tablet',      // 'tablet' | 'strip' | 'open_strip'
    medScale: 1.0,
    medSpin: true,
    dissMode: 'exploded',   // 'original' | 'xray' | 'exploded' | 'cutaway'
    dissLayer: 'all',       // 'all' | 'coating' | 'matrix' | 'api'
    molIdx: 0,
    molRep: 'ball_stick',   // 'ball_stick' | 'space_filling' | 'wireframe'
    atomSym: 'C',
    atomShowCore: true,
    atomShowValence: true,
    digStep: 0,             // 0..3
    mfgStage: 0,            // 0..5
    mfgPlaying: true,
    qcTest: 'hardness',
    qcParam: 95,
    statusText: 'Explore any zone or point-and-click stations',
    // Three.js internals
    scene: null,
    camera: null,
    renderer: null,
    rig: null,
    loader: new GLTFLoader(),
    floorMeshes: [],
    interactables: [],
    hoverObj: null,
    grabbedObj: null,
    grabRestoreParent: null,
    grabCtrlIdx: -1,
    controllers: [],
    reticle: null,
    hoveredFloorPt: null,
    // Dynamic zone groups
    heroPedestalGrp: null,
    heroAssetGrp: null,
    dissGrp: null,
    molGrp: null,
    atomGrp: null,
    digGrp: null,
    moaGrp: null,
    mfgGrp: null,
    mfgMixer: null,
    qcGrp: null,
    qcMovingMesh: null,
    // Spatial 3D console
    spatialCanvas: null,
    spatialCtx: null,
    spatialTex: null,
    spatialMesh: null,
    spatialBtns: [],
    // Desktop walkthrough inputs
    keys: {},
    yaw: 0,
    pitch: -0.04,
    dragging: false,
    lastPtr: { x: 0, y: 0 },
    touchMove: { f: 0, s: 0 },
    lastTickMs: 0,
    clockPhase: 0,
    audioCtx: null,
    lastAudioCue: null,
};

function resolveUrl(p) {
    return typeof window.galResolveUrl === 'function' ? window.galResolveUrl(p) : p;
}

function pruneVrInteractables() {
    if (!vrState.scene) return;
    vrState.interactables = vrState.interactables.filter(o => {
        let cur = o;
        while (cur) {
            if (cur === vrState.scene) return true;
            cur = cur.parent;
        }
        return false;
    });
}

function playVrSpatialCue(freq = 520, worldPos = null, duration = 0.14) {
    try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return null;
        if (!vrState.audioCtx) vrState.audioCtx = new AC();
        const ctx = vrState.audioCtx;
        if (ctx.state === 'suspended' && ctx.resume) ctx.resume().catch(() => {});

        const volEl = document.getElementById('voice-vol');
        const masterVol = volEl ? Math.max(0, Math.min(1, parseFloat(volEl.value || '0.9'))) : 0.9;
        let panVal = 0;
        if (worldPos && vrState.camera) {
            const localPos = worldPos.clone();
            vrState.camera.worldToLocal(localPos);
            panVal = THREE.MathUtils.clamp(localPos.x / Math.max(2.0, localPos.length()), -1, 1);
        }

        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, ctx.currentTime);
        gain.gain.setValueAtTime(0.0001, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(Math.max(0.01, 0.12 * masterVol), ctx.currentTime + 0.018);
        gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + duration);

        if (typeof ctx.createStereoPanner === 'function') {
            const panner = ctx.createStereoPanner();
            panner.pan.setValueAtTime(panVal, ctx.currentTime);
            osc.connect(gain);
            gain.connect(panner);
            panner.connect(ctx.destination);
        } else {
            osc.connect(gain);
            gain.connect(ctx.destination);
        }
        osc.start();
        osc.stop(ctx.currentTime + duration + 0.02);
        vrState.lastAudioCue = { freq, pan: Number(panVal.toFixed(3)), state: ctx.state, ts: Date.now() };
        return vrState.lastAudioCue;
    } catch (_) {
        return null;
    }
}

function disposeObj(root) {
    if (!root) return;
    if (typeof window.disposeObject3D === 'function') {
        window.disposeObject3D(root);
        return;
    }
    root.traverse(o => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
            const ms = Array.isArray(o.material) ? o.material : [o.material];
            ms.forEach(m => m && m.dispose && m.dispose());
        }
    });
}

function loadGlbShared(url, cb) {
    if (typeof window.sharedLoadGlb === 'function') {
        window.sharedLoadGlb(url, vrState.loader, cb);
    } else {
        vrState.loader.load(resolveUrl(url), cb);
    }
}

async function fetchTwinCatalog() {
    if (vrState.twinAll) return vrState.twinAll;
    const fn = window.cachedJsonFetch || (async u => (await fetch(resolveUrl(u))).json());
    const d = await fn('/api/digital-twin/all');
    vrState.twinAll = d.twins || {};
    return vrState.twinAll;
}

async function fetchMedMolecules(medName) {
    const slug = medName.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
    if (vrState.molCache[slug]) return vrState.molCache[slug];
    const fn = window.cachedJsonFetch || (async u => (await fetch(resolveUrl(u))).json());
    const d = await fn(`/api/molecules/${encodeURIComponent(slug)}`);
    vrState.molCache[slug] = d;
    return d;
}

// ============================================================================
// 1. WEBXR CAPABILITY DETECTION (NO FAKE HEADSET CLAIMS)
// ============================================================================
export async function checkVrCapability() {
    const badge = document.getElementById('vr-compat-badge');
    const enterBtn = document.getElementById('vr-btn-enter-xr');
    const isSecure = window.isSecureContext || ['localhost', '127.0.0.1'].includes(location.hostname);

    if (!isSecure) {
        vrState.vrSupported = false;
        vrState.supportReason = 'WebXR requires HTTPS (or localhost). Running Desktop/Mobile 3D Walkthrough Mode.';
    } else if (!navigator.xr || typeof navigator.xr.isSessionSupported !== 'function') {
        vrState.vrSupported = false;
        vrState.supportReason = 'Browser lacks WebXR API (e.g. desktop without headset extension or iOS Safari). Full Interactive 3D Lab Walkthrough Mode enabled.';
    } else {
        try {
            const ok = await navigator.xr.isSessionSupported('immersive-vr');
            vrState.vrSupported = !!ok;
            vrState.supportReason = ok
                ? 'WebXR immersive-vr supported! Ready for headset + spatial controllers (Meta Quest / OpenXR).'
                : 'No active immersive-vr headset runtime detected on this browser. Full Interactive 3D Lab Walkthrough Mode enabled.';
        } catch (err) {
            vrState.vrSupported = false;
            vrState.supportReason = `WebXR check returned fallback mode (${err.message || err}). Full 3D Walkthrough ready.`;
        }
    }

    if (badge) {
        badge.textContent = vrState.vrSupported ? '🟢 WebXR VR Ready · Desktop 3D Ready' : '💻 Desktop / Mobile 3D Lab Mode (WebXR Headset Not Active)';
    }
    const reasonEl = document.getElementById('vr-compat-note');
    if (reasonEl) reasonEl.textContent = vrState.supportReason;
    if (enterBtn) {
        enterBtn.disabled = !vrState.vrSupported;
        enterBtn.title = vrState.vrSupported ? 'Launch WebXR Headset VR Session' : vrState.supportReason;
        enterBtn.textContent = vrState.vrSupported ? '🥽 Enter VR Headset (WebXR)' : '🥽 Headset Unavailable (Using 3D Lab)';
    }
    return { supported: vrState.vrSupported, reason: vrState.supportReason };
}
window.checkVrCapability = checkVrCapability;

// ============================================================================
// 2. SPATIAL IN-VR 3D CONSOLE TEXTURE (READABLE MENU INSIDE HEADSET & DESKTOP)
// ============================================================================
function ensureSpatialConsole() {
    if (vrState.spatialMesh) return;
    const c = document.createElement('canvas');
    c.width = 1024;
    c.height = 640;
    vrState.spatialCanvas = c;
    vrState.spatialCtx = c.getContext('2d');
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    vrState.spatialTex = tex;

    const geo = new THREE.PlaneGeometry(1.48, 0.92);
    const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.95, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(0.0, 0.84, -1.48);
    mesh.rotation.x = -0.36;
    mesh.scale.setScalar(0.82);
    mesh.userData.isSpatialConsole = true;
    vrState.spatialMesh = mesh;
    vrState.rig.add(mesh);
    vrState.interactables.push(mesh);
    redrawSpatialConsole();
}

function redrawSpatialConsole() {
    const ctx = vrState.spatialCtx;
    if (!ctx) return;
    const W = 1024, H = 640;
    vrState.spatialBtns = [];

    ctx.fillStyle = '#091124';
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 4;
    ctx.strokeRect(4, 4, W - 8, H - 8);

    // Header
    ctx.fillStyle = '#0f1f3d';
    ctx.fillRect(10, 10, W - 20, 68);
    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 26px sans-serif';
    ctx.fillText(`VR PHARMACEUTICAL LAB · ${vrState.med.toUpperCase()}`, 26, 46);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '18px sans-serif';
    const curZ = ZONES.find(z => z.id === vrState.zone) || ZONES[0];
    ctx.fillText(`Current Zone: ${curZ.title} | Mode: ${vrState.xrSession ? 'WebXR Headset' : '3D Walkthrough'}`, 26, 70);

    const drawBtn = (x, y, w, h, label, active, color, onClick) => {
        ctx.fillStyle = active ? (color || '#0284c7') : '#1e293b';
        ctx.fillRect(x, y, w, h);
        ctx.strokeStyle = active ? '#7dd3fc' : '#475569';
        ctx.lineWidth = 2;
        ctx.strokeRect(x, y, w, h);
        ctx.fillStyle = '#f8fafc';
        ctx.font = active ? 'bold 17px sans-serif' : '16px sans-serif';
        ctx.fillText(label, x + 12, y + h * 0.62);
        vrState.spatialBtns.push({ u0: x / W, u1: (x + w) / W, v0: 1 - (y + h) / H, v1: 1 - y / H, onClick });
    };

    // Row 1: 5 Medicines
    ctx.fillStyle = '#94a3b8';
    ctx.font = 'bold 15px sans-serif';
    ctx.fillText('MEDICINE SELECTION:', 24, 106);
    ALL_MEDS.forEach((m, i) => {
        drawBtn(24 + i * 196, 114, 186, 42, m, vrState.med === m, MED_ACCENTS[m], () => window.vrSelectMedicine(m));
    });

    // Row 2-3: 8 Lab Zones Teleport
    ctx.fillStyle = '#94a3b8';
    ctx.fillText('TELEPORT TO LABORATORY ZONE:', 24, 182);
    ZONES.forEach((z, i) => {
        const col = i % 4, row = Math.floor(i / 4);
        drawBtn(24 + col * 246, 192 + row * 52, 236, 44, z.title, vrState.zone === z.id, '#0d9488', () => window.vrTeleportZone(z.id));
    });

    // Row 4: Contextual Zone Controls
    ctx.fillStyle = '#94a3b8';
    ctx.fillText('ZONE ACTIONS & SCIENTIFIC MODE:', 24, 322);
    const zActions = getZoneActionSpecs();
    zActions.slice(0, 4).forEach((act, i) => {
        drawBtn(24 + i * 246, 334, 236, 46, act.label, act.active, '#0284c7', act.run);
    });

    // Live Scientific Readout Box
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(24, 396, W - 48, 152);
    ctx.strokeStyle = '#334155';
    ctx.strokeRect(24, 396, W - 48, 152);
    ctx.fillStyle = '#7dd3fc';
    ctx.font = 'bold 19px sans-serif';
    ctx.fillText(vrState.statusText.slice(0, 86), 38, 428);

    const lines = wrapCanvasText(getZoneSummaryText(), 84).slice(0, 4);
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '17px sans-serif';
    lines.forEach((ln, idx) => ctx.fillText(ln, 38, 462 + idx * 24));

    // Bottom Audio & Exit Controls
    drawBtn(24,  566, 155, 50, '▶ Play Voice', false, '#0284c7', () => window.voicePlayCurrent && window.voicePlayCurrent());
    drawBtn(190, 566, 130, 50, '⏸ Pause',     false, '#334155', () => window.voicePause && window.voicePause());
    drawBtn(330, 566, 135, 50, '⏯ Resume',    false, '#334155', () => window.voiceResume && window.voiceResume());
    drawBtn(475, 566, 165, 50, '↺ Reset View', false, '#334155', () => window.vrTeleportZone('atrium'));
    drawBtn(650, 566, 170, 50, 'Hide / Pin HUD', false, '#475569', () => window.vrToggleSpatialConsole());
    drawBtn(830, 566, 170, 50, vrState.xrSession ? '✕ Exit VR' : 'Close VR Tab', false, '#dc2626', () => {
        if (vrState.xrSession) window.vrExitSession();
        else window.switchPageSection && window.switchPageSection('identifier');
    });

    if (vrState.spatialTex) vrState.spatialTex.needsUpdate = true;
}

function wrapCanvasText(str, maxChars) {
    const words = String(str || '').split(/\s+/);
    const out = [];
    let cur = '';
    for (const w of words) {
        if ((cur + ' ' + w).trim().length > maxChars) {
            out.push(cur);
            cur = w;
        } else {
            cur = (cur + ' ' + w).trim();
        }
    }
    if (cur) out.push(cur);
    return out;
}

function getZoneActionSpecs() {
    if (vrState.zone === 'atrium') {
        return [
            { label: '💊 Show Tablet', active: vrState.medMode === 'tablet', run: () => window.vrSetAtriumMode('tablet') },
            { label: '📦 Blister Strip', active: vrState.medMode === 'strip', run: () => window.vrSetAtriumMode('strip') },
            { label: '📂 Open Blister', active: vrState.medMode === 'open_strip', run: () => window.vrSetAtriumMode('open_strip') },
            { label: `🔄 Spin: ${vrState.medSpin ? 'ON' : 'OFF'}`, active: vrState.medSpin, run: () => window.vrToggleMedSpin() },
        ];
    }
    if (vrState.zone === 'dissection') {
        return [
            { label: 'Exploded View', active: vrState.dissMode === 'exploded', run: () => window.vrSetDissectionMode('exploded') },
            { label: 'X-Ray View', active: vrState.dissMode === 'xray', run: () => window.vrSetDissectionMode('xray') },
            { label: 'Cutaway Layers', active: vrState.dissMode === 'cutaway', run: () => window.vrSetDissectionMode('cutaway') },
            { label: `Layer: ${vrState.dissLayer}`, active: vrState.dissLayer !== 'all', run: () => window.vrCycleDissectionLayer() },
        ];
    }
    if (vrState.zone === 'molecules') {
        return [
            { label: 'Ball & Stick', active: vrState.molRep === 'ball_stick', run: () => window.vrSetMolMode('ball_stick') },
            { label: 'Space-Filling', active: vrState.molRep === 'space_filling', run: () => window.vrSetMolMode('space_filling') },
            { label: 'Wireframe', active: vrState.molRep === 'wireframe', run: () => window.vrSetMolMode('wireframe') },
            { label: 'Next Ingredient', active: false, run: () => window.vrNextMoleculeIngredient() },
        ];
    }
    if (vrState.zone === 'atomic') {
        return [
            { label: 'Next Element', active: false, run: () => window.vrNextAtomicElement() },
            { label: `Core 1s: ${vrState.atomShowCore ? 'ON' : 'OFF'}`, active: vrState.atomShowCore, run: () => window.vrToggleAtomicPart('core') },
            { label: `Valence: ${vrState.atomShowValence ? 'ON' : 'OFF'}`, active: vrState.atomShowValence, run: () => window.vrToggleAtomicPart('valence') },
            { label: 'Full Atom Cloud', active: vrState.atomShowCore && vrState.atomShowValence, run: () => window.vrToggleAtomicPart('all') },
        ];
    }
    if (vrState.zone === 'digestion') {
        return [
            { label: '1. Oral / Stomach', active: vrState.digStep === 0, run: () => window.vrSetDigestionStage(0) },
            { label: '2. Disintegration', active: vrState.digStep === 1, run: () => window.vrSetDigestionStage(1) },
            { label: '3. Villi Uptake', active: vrState.digStep === 2, run: () => window.vrSetDigestionStage(2) },
            { label: '4. Bloodstream', active: vrState.digStep === 3, run: () => window.vrSetDigestionStage(3) },
        ];
    }
    if (vrState.zone === 'mechanism') {
        return [
            { label: 'Inspect Target', active: true, run: () => { vrState.statusText = 'Drug-Target Binding Context (Verified Pathway Only)'; refreshAllZonesInfo(); } },
            { label: 'Open Molecules', active: false, run: () => window.vrTeleportZone('molecules') },
            { label: 'Open Digestion', active: false, run: () => window.vrTeleportZone('digestion') },
            { label: 'Speak MOA', active: false, run: () => narrateCurrentVrContext() },
        ];
    }
    if (vrState.zone === 'manufacturing') {
        return [
            { label: 'Prev Process', active: false, run: () => window.vrStepManufacturing(-1) },
            { label: 'Next Process', active: false, run: () => window.vrStepManufacturing(1) },
            { label: `Anim: ${vrState.mfgPlaying ? 'PLAY' : 'PAUSE'}`, active: vrState.mfgPlaying, run: () => window.vrToggleMfgPlay() },
            { label: 'To QC Bench', active: false, run: () => window.vrTeleportZone('qc') },
        ];
    }
    return [
        { label: 'Hardness Test', active: vrState.qcTest === 'hardness', run: () => window.vrSelectQcTest('hardness') },
        { label: 'Dissolution Test', active: vrState.qcTest === 'dissolution', run: () => window.vrSelectQcTest('dissolution') },
        { label: 'Disintegration', active: vrState.qcTest === 'disintegration', run: () => window.vrSelectQcTest('disintegration') },
        { label: 'Friability', active: vrState.qcTest === 'friability', run: () => window.vrSelectQcTest('friability') },
    ];
}

function getZoneSummaryText() {
    const t = vrState.twinAll && vrState.twinAll[vrState.med];
    if (!t) return 'Loading verified pharmaceutical dossier from Flask API...';
    if (vrState.zone === 'atrium') {
        const tg = t.twinGeometry;
        return `${t.brandName} | ${tg.shape} (${tg.tabsPerStrip} tabs, ${tg.stripLayout}). Ratio LxWxT: ${tg.lengthMm} x ${tg.widthMm} x ${tg.thickMm}. Trigger grip/drag to rotate.`;
    }
    if (vrState.zone === 'dissection') {
        return `Conceptual Cutaway (${t.dosageForm}): ${t.tabletAppearance}. Outer coat vs matrix visual only unless bilayered (Montair).`;
    }
    if (vrState.zone === 'molecules') {
        const mol = (t.activeMolecules || [])[vrState.molIdx] || {};
        return `${mol.name || 'Active Ingredient'}: ${mol.formula || ''} | MW ${mol.molecularWeight || ''} | ${mol.atomCount || 0} atoms. Click sphere/bond in 3D.`;
    }
    if (vrState.zone === 'atomic') {
        const im = VR_ISOTOPE_META[vrState.atomSym] || { p: 6, n: 6, e: 6, mass: '-', cfg: '-' };
        return `Element ${vrState.atomSym} (Z=${im.p}, Mass ${im.mass}): ${im.p} Protons, ${im.n} Neutrons, Config ${im.cfg}. Conceptual probability clouds.`;
    }
    if (vrState.zone === 'digestion') {
        const ds = (t.digestionStages || [])[vrState.digStep] || {};
        return `Educational Journey Step ${vrState.digStep + 1}/4 (${ds.organ || ''}): ${ds.summary || ''}`;
    }
    if (vrState.zone === 'mechanism') {
        const moa = t.mechanismOfAction || {};
        return `Verified Mechanism (${moa.title || ''}): ${moa.biologicalEffect || ''}`;
    }
    if (vrState.zone === 'manufacturing') {
        const stages = ['1. Powder Mixing (V-Blender)', '2. Wet Granulation', '3. Fluid-Bed Drying', '4. Rotary Compression', '5. Film/Sugar Coating', '6. Blister Sealing'];
        return `Educational Process ${stages[vrState.mfgStage]} — Generic industrial workflow illustration (not proprietary brand batch SOP).`;
    }
    const qMap = {
        hardness: `Educational Hardness Sim: Applied diametral platen load ~${vrState.qcParam} N.`,
        dissolution: `Educational Dissolution Sim: USP Paddle stirring at 50 RPM, pH 6.8 medium.`,
        disintegration: `Educational Disintegration Sim: 30 cycles/min at 37 C (${t.dosageForm}).`,
        friability: `Educational Friability Sim: 100 drum revolutions mechanical abrasion check.`,
    };
    return `${qMap[vrState.qcTest] || ''} [SIMULATED VALUE — NOT actual laboratory batch test]`;
}

// ============================================================================
// 3. ARCHITECTURAL LABORATORY INTERIOR + 8 INTERACTIVE ZONES
// ============================================================================
function makeWallSign(title, subtitle, bgHex = '#0b1730', accentHex = '#38bdf8') {
    const c = document.createElement('canvas');
    c.width = 512; c.height = 192;
    const ctx = c.getContext('2d');
    ctx.fillStyle = bgHex;
    ctx.fillRect(0, 0, 512, 192);
    ctx.strokeStyle = accentHex;
    ctx.lineWidth = 6;
    ctx.strokeRect(4, 4, 504, 184);
    ctx.fillStyle = accentHex;
    ctx.font = 'bold 30px sans-serif';
    ctx.fillText(title, 24, 62);
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '20px sans-serif';
    wrapCanvasText(subtitle, 38).slice(0, 3).forEach((ln, i) => ctx.fillText(ln, 24, 102 + i * 28));
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(
        new THREE.PlaneGeometry(3.2, 1.2),
        new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide })
    );
    return m;
}

function buildLaboratoryArchitecture(scene) {
    scene.background = new THREE.Color(0x0b1322);
    scene.fog = new THREE.FogExp2(0x0b1322, 0.018);

    // Clean-room tiled floor + lab walls + glass atrium trim (low-poly for 72/90Hz VR performance)
    const floorCanvas = document.createElement('canvas');
    floorCanvas.width = 256; floorCanvas.height = 256;
    const fctx = floorCanvas.getContext('2d');
    fctx.fillStyle = '#142033'; fctx.fillRect(0, 0, 256, 256);
    fctx.strokeStyle = '#1f3654'; fctx.lineWidth = 3;
    fctx.strokeRect(0, 0, 256, 256);
    fctx.strokeRect(128, 0, 128, 256);
    fctx.strokeRect(0, 128, 256, 128);
    const floorTex = new THREE.CanvasTexture(floorCanvas);
    floorTex.wrapS = floorTex.wrapT = THREE.RepeatWrapping;
    floorTex.repeat.set(22, 18);

    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(36, 34),
        new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.42, metalness: 0.18 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(0, 0, -3.0);
    floor.receiveShadow = true;
    floor.userData.isTeleportFloor = true;
    scene.add(floor);
    vrState.floorMeshes.push(floor);

    // Laboratory Ceiling & Sterile Light Panels
    const ceil = new THREE.Mesh(
        new THREE.PlaneGeometry(36, 34),
        new THREE.MeshStandardMaterial({ color: 0x0f1a2e, roughness: 0.85, side: THREE.BackSide })
    );
    ceil.rotation.x = -Math.PI / 2;
    ceil.position.set(0, 5.2, -3.0);
    scene.add(ceil);

    const lightBarGeo = new THREE.BoxGeometry(3.8, 0.08, 0.55);
    const lightBarMat = new THREE.MeshBasicMaterial({ color: 0xe0f2fe });
    [[-8, -5], [0, -2], [8, -5], [-8, 6], [8, 6], [0, -11]].forEach(([lx, lz]) => {
        const bar = new THREE.Mesh(lightBarGeo, lightBarMat);
        bar.position.set(lx, 5.1, lz);
        scene.add(bar);
    });

    // Clean-Room Enclosure Perimeter Walls + Display Shelving alcoves
    const wallMat = new THREE.MeshStandardMaterial({ color: 0x16243b, roughness: 0.65, metalness: 0.15 });
    const walls = [
        [36, 5.2, 0.3, 0, 2.6, -20.0],
        [36, 5.2, 0.3, 0, 2.6, 14.0],
        [0.3, 5.2, 34, -18.0, 2.6, -3.0],
        [0.3, 5.2, 34, 18.0, 2.6, -3.0],
    ];
    walls.forEach(([w, h, d, x, y, z]) => {
        const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wallMat);
        m.position.set(x, y, z);
        scene.add(m);
    });

    // 8 Illuminated Floor Teleport Pads & Overhead Lab Signs
    const padGeo = new THREE.CylinderGeometry(0.65, 0.72, 0.04, 24);
    ZONES.forEach(z => {
        const padMat = new THREE.MeshStandardMaterial({
            color: z.color, emissive: z.color, emissiveIntensity: 0.35, roughness: 0.3,
        });
        const pad = new THREE.Mesh(padGeo, padMat);
        pad.position.set(z.pad[0], 0.02, z.pad[2]);
        pad.userData.teleportZoneId = z.id;
        scene.add(pad);
        vrState.interactables.push(pad);

        const sign = makeWallSign(z.title, 'Click or Point-Trigger to Explore', '#0f172a', '#' + z.color.toString(16).padStart(6, '0'));
        sign.position.set(z.look[0], 3.35, z.look[2]);
        sign.lookAt(z.pos[0], 3.35, z.pos[2]);
        scene.add(sign);
    });

    // Efficient 3-light studio rig optimized for headset framerates
    scene.add(new THREE.HemisphereLight(0xeef6ff, 0x1e293b, 1.35));
    const dir = new THREE.DirectionalLight(0xffffff, 1.9);
    dir.position.set(6, 11, 7);
    scene.add(dir);
    const fill = new THREE.DirectionalLight(0x38bdf8, 0.85);
    fill.position.set(-7, 6, -9);
    scene.add(fill);

    // Pre-build 5 Medicine Pedestal Arc in Atrium
    const pedBaseGeo = new THREE.CylinderGeometry(0.42, 0.48, 0.88, 18);
    const pedMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.35, metalness: 0.55 });
    const xs = [-3.2, -1.6, 0.0, 1.6, 3.2];
    const zs = [-3.6, -4.1, -4.3, -4.1, -3.6];
    ALL_MEDS.forEach((medName, i) => {
        const grp = new THREE.Group();
        grp.position.set(xs[i], 0, zs[i]);
        const ped = new THREE.Mesh(pedBaseGeo, pedMat);
        ped.position.y = 0.44;
        ped.userData.selectMedicine = medName;
        grp.add(ped);
        vrState.interactables.push(ped);

        const ring = new THREE.Mesh(
            new THREE.TorusGeometry(0.43, 0.02, 8, 28),
            new THREE.MeshBasicMaterial({ color: MED_ACCENTS[medName] })
        );
        ring.rotation.x = Math.PI / 2;
        ring.position.y = 0.89;
        grp.add(ring);

        const lbl = makeWallSign(medName, 'Pedestal: Select & Inspect', '#091124', MED_ACCENTS[medName]);
        lbl.scale.set(0.38, 0.38, 0.38);
        lbl.position.set(0, 1.65, 0);
        grp.add(lbl);
        scene.add(grp);

        const slug = medName === 'Meftal 250 DT' ? 'meftal' : medName.toLowerCase();
        loadGlbShared(`/app/models/${slug}_tablet.glb`, (gltf) => {
            const root = gltf.scene;
            const b = new THREE.Box3().setFromObject(root);
            const sz = new THREE.Vector3(), ctr = new THREE.Vector3();
            b.getSize(sz); b.getCenter(ctr);
            const sc = 0.46 / Math.max(sz.x, sz.y, sz.z, 0.01);
            root.scale.setScalar(sc);
            root.position.sub(ctr.multiplyScalar(sc));
            root.position.y += 1.12;
            root.traverse(o => { if (o.isMesh) { o.userData.selectMedicine = medName; vrState.interactables.push(o); } });
            grp.add(root);
        });
    });

    // Central Active Inspection Station (Zone 1)
    vrState.heroPedestalGrp = new THREE.Group();
    vrState.heroPedestalGrp.position.set(0, 0, -1.6);
    const desk = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 0.92, 24), pedMat);
    desk.position.y = 0.46;
    vrState.heroPedestalGrp.add(desk);
    vrState.heroAssetGrp = new THREE.Group();
    vrState.heroAssetGrp.position.set(0, 1.24, 0);
    vrState.heroAssetGrp.userData.grabbable = true;
    vrState.heroPedestalGrp.add(vrState.heroAssetGrp);
    scene.add(vrState.heroPedestalGrp);

    // Zone 2..8 containers
    const mkGrp = (x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); scene.add(g); return g; };
    vrState.dissGrp = mkGrp(-10.0, 1.35, -5.5);
    vrState.molGrp  = mkGrp(10.0, 1.50, -5.5);
    vrState.atomGrp = mkGrp(11.0, 1.50, 6.2);
    vrState.digGrp  = mkGrp(-10.5, 1.10, 6.2);
    vrState.moaGrp  = mkGrp(0.0, 1.40, -13.2);
    vrState.mfgGrp  = mkGrp(-11.5, 0.0, -13.5);
    vrState.qcGrp   = mkGrp(11.5, 0.0, -13.5);

    // Teleport Target Ring
    vrState.reticle = new THREE.Mesh(
        new THREE.RingGeometry(0.22, 0.30, 24),
        new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide })
    );
    vrState.reticle.rotation.x = -Math.PI / 2;
    vrState.reticle.visible = false;
    scene.add(vrState.reticle);
}

// ============================================================================
// 4. POPULATE ZONE CONTENTS DYNAMICALLY FROM VERIFIED MEDICINE DATA
// ============================================================================
async function refreshAllMedicineZones() {
    const twins = await fetchTwinCatalog();
    const t = twins[vrState.med];
    const molData = await fetchMedMolecules(vrState.med);
    if (!t) return;

    await rebuildAtriumHeroAsset(t);
    rebuildDissectionZone(t);
    rebuildMolecularZone(molData);
    rebuildAtomicZone(molData);
    rebuildDigestionZone(t);
    rebuildMechanismZone(t, molData);
    ensureManufacturingZoneLoaded();
    rebuildQcZone(t);

    vrState.statusText = `${vrState.med} loaded across all 8 VR laboratory zones`;
    redrawSpatialConsole();
    updateDesktopSidebarUI(t, molData);
}

function rebuildAtriumHeroAsset(t) {
    return new Promise(resolve => {
        if (!vrState.heroAssetGrp) return resolve();
        while (vrState.heroAssetGrp.children.length) {
            const c = vrState.heroAssetGrp.children[0];
            vrState.heroAssetGrp.remove(c);
            disposeObj(c);
        }
        pruneVrInteractables();
        const url = vrState.medMode === 'tablet' ? t.models.tabletGlb : t.models.stripGlb;
        loadGlbShared(url, (gltf) => {
            const root = gltf.scene;
            const b = new THREE.Box3().setFromObject(root);
            const sz = new THREE.Vector3(), ctr = new THREE.Vector3();
            b.getSize(sz); b.getCenter(ctr);
            const baseSpan = vrState.medMode === 'tablet' ? 0.58 : 0.92;
            const sc = (baseSpan * vrState.medScale) / Math.max(sz.x, sz.y, sz.z, 0.01);
            root.scale.setScalar(sc);
            root.position.sub(ctr.multiplyScalar(sc));

            // If "Open Blister", smoothly lift translucent blister pocket meshes slightly to reveal tablets inside
            if (vrState.medMode === 'open_strip') {
                root.traverse(o => {
                    if (!o.isMesh) return;
                    const n = (o.name || '').toLowerCase();
                    if (n.includes('plastic') || n.includes('blister') || n.includes('cover') || n.includes('dome')) {
                        o.position.y += 0.35;
                        o.material = o.material.clone();
                        o.material.transparent = true;
                        o.material.opacity = 0.36;
                    }
                });
            }
            root.traverse(o => {
                if (o.isMesh) { o.userData.grabbable = true; vrState.interactables.push(o); }
            });
            vrState.heroAssetGrp.add(root);
            resolve();
        });
    });
}

function rebuildDissectionZone(t) {
    const grp = vrState.dissGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }

    const col = parseInt(MED_ACCENTS[vrState.med].replace('#', ''), 16) || 0x38bdf8;
    const isExp = vrState.dissMode === 'exploded';
    const isXray = vrState.dissMode === 'xray';
    const isCut = vrState.dissMode === 'cutaway';

    const sepY = isExp ? 0.42 : 0.0;
    const coatAlpha = (isXray || vrState.dissLayer === 'matrix' || vrState.dissLayer === 'api') ? 0.25 : 0.92;

    // 1. Top Film/Sugar Coating Half (conceptual shell)
    const coatGeo = new THREE.SphereGeometry(0.46, 26, 18, 0, Math.PI * 2, 0, isCut ? Math.PI * 0.48 : Math.PI * 0.52);
    const coatMat = new THREE.MeshStandardMaterial({
        color: col, roughness: 0.25, metalness: 0.15,
        transparent: coatAlpha < 1, opacity: coatAlpha, side: THREE.DoubleSide,
    });
    const topCoat = new THREE.Mesh(coatGeo, coatMat);
    topCoat.scale.set(1.25, 0.58, 0.85);
    topCoat.position.y = sepY;
    topCoat.userData.dissInfo = `Outer Coating / Surface Layer (${t.tabletAppearance})`;
    grp.add(topCoat);

    // 2. Illustrative Core Matrix Region (conceptual excipient carrier)
    const coreMat = new THREE.MeshStandardMaterial({
        color: 0xe2e8f0, roughness: 0.72,
        transparent: vrState.dissLayer === 'coating' || isXray,
        opacity: vrState.dissLayer === 'coating' ? 0.2 : (isXray ? 0.45 : 0.95),
    });
    const coreMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.22, 24), coreMat);
    coreMesh.scale.set(1.18, 1.0, 0.80);
    coreMesh.userData.dissInfo = `Illustrative Core Matrix (${t.safety?.excipientsSummary || 'Excipients q.s.'})`;
    grp.add(coreMesh);

    // 3. Highlighted Active Pharmaceutical Ingredient (API) Nodes inside Conceptual Core
    const mols = t.activeMolecules || [];
    const apiGroup = new THREE.Group();
    apiGroup.position.y = -sepY * 0.5;
    mols.forEach((m, i) => {
        const mCol = parseInt(String(m.moleculeColorHex || '#38BDF8').replace('#', ''), 16);
        const sp = new THREE.Mesh(
            new THREE.IcosahedronGeometry(0.14, 1),
            new THREE.MeshStandardMaterial({ color: mCol, emissive: mCol, emissiveIntensity: 0.45, roughness: 0.2 })
        );
        sp.position.set((i - (mols.length - 1) / 2) * 0.34, isExp ? 0.18 : 0.0, 0);
        sp.userData.dissInfo = `API: ${m.name} (${m.strength}) — ${m.formula}`;
        apiGroup.add(sp);
    });
    grp.add(apiGroup);
}

function rebuildMolecularZone(molData) {
    const grp = vrState.molGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }
    pruneVrInteractables();

    const list = (molData && molData.activeIngredients) || [];
    if (!list.length) return;
    if (vrState.molIdx >= list.length) vrState.molIdx = 0;
    const mol = list[vrState.molIdx];
    const atoms = mol.atoms || [];
    const bonds = mol.bonds || [];

    // Normalize scale to large 2.0m walk-around centerpiece
    let maxR = 1.0;
    atoms.forEach(a => { maxR = Math.max(maxR, Math.abs(a.x), Math.abs(a.y), Math.abs(a.z)); });
    const sc = 1.25 / maxR;
    const coords = atoms.map(a => new THREE.Vector3(a.x * sc, a.y * sc, a.z * sc));

    const rScale = vrState.molRep === 'space_filling' ? 2.35 : (vrState.molRep === 'wireframe' ? 0.38 : 1.0);
    const sphGeo = new THREE.SphereGeometry(1, 14, 10);

    atoms.forEach(a => {
        const cpk = parseInt(a.cpkHex, 16) || 0x94a3b8;
        const m = new THREE.Mesh(
            sphGeo,
            new THREE.MeshStandardMaterial({
                color: cpk, roughness: 0.25, metalness: 0.18, wireframe: vrState.molRep === 'wireframe',
            })
        );
        m.scale.setScalar((a.radius || 0.28) * sc * 0.85 * rScale);
        m.position.set(a.x * sc, a.y * sc, a.z * sc);
        m.userData.vrAtom = a;
        grp.add(m);
        vrState.interactables.push(m);
    });

    if (vrState.molRep !== 'space_filling') {
        const up = new THREE.Vector3(0, 1, 0);
        bonds.forEach(b => {
            const p1 = coords[(b.a !== undefined) ? b.a : (b.aid1 - 1)];
            const p2 = coords[(b.b !== undefined) ? b.b : (b.aid2 - 1)];
            if (!p1 || !p2) return;
            const diff = new THREE.Vector3().subVectors(p2, p1);
            const len = diff.length();
            if (len < 1e-4) return;
            const geo = new THREE.CylinderGeometry(0.032, 0.032, len, 8);
            const mat = new THREE.MeshStandardMaterial({
                color: 0xcbd5e1, roughness: 0.3, metalness: 0.5, wireframe: vrState.molRep === 'wireframe',
            });
            const cyl = new THREE.Mesh(geo, mat);
            cyl.position.copy(p1).add(p2).multiplyScalar(0.5);
            cyl.quaternion.setFromUnitVectors(up, diff.clone().normalize());
            grp.add(cyl);
        });
    }
}

function rebuildAtomicZone(molData) {
    const grp = vrState.atomGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }

    const list = (molData && molData.activeIngredients) || [];
    const mol = list[vrState.molIdx] || list[0] || { elements: [{ symbol: 'C', atomicNumber: 6 }] };
    const elems = mol.elements || [{ symbol: 'C', atomicNumber: 6 }];
    if (!elems.some(e => e.symbol === vrState.atomSym)) {
        vrState.atomSym = (elems.find(e => e.symbol !== 'C' && e.symbol !== 'H') || elems[0]).symbol;
    }

    const im = VR_ISOTOPE_META[vrState.atomSym] || { p: 6, n: 6, e: 6, mass: '12 u', cfg: '-' };
    // Nucleus Fibonacci cluster (Protons red, Neutrons slate)
    const nucGrp = new THREE.Group();
    const nGeo = new THREE.SphereGeometry(0.055, 10, 8);
    const pMat = new THREE.MeshStandardMaterial({ color: 0xef4444, emissive: 0xb91c1c, emissiveIntensity: 0.65 });
    const nMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.35, metalness: 0.4 });
    const tot = im.p + im.n;
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < tot; i++) {
        const y = tot > 1 ? 1 - (i / (tot - 1)) * 2 : 0;
        const r = 0.22 * Math.cbrt((i + 1) / tot);
        const sq = Math.sqrt(Math.max(0, 1 - y * y));
        const th = golden * i;
        const sph = new THREE.Mesh(nGeo, (i % 2 === 0 && i / 2 < im.p) ? pMat : nMat);
        sph.position.set(r * sq * Math.cos(th), r * y, r * sq * Math.sin(th));
        nucGrp.add(sph);
    }
    grp.add(nucGrp);

    // Conceptual Electron Probability Cloud (Core + Valence, NO planetary orbits)
    const mkCloud = (count, isVal, colHex) => {
        const pos = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
            if (!isVal) {
                const u = Math.random() * 2 - 1, phi = Math.random() * Math.PI * 2;
                const rad = 0.25 + Math.pow(Math.random(), 0.72) * 0.55;
                const sq = Math.sqrt(Math.max(0, 1 - u * u));
                pos[i * 3] = rad * sq * Math.cos(phi); pos[i * 3 + 1] = rad * u; pos[i * 3 + 2] = rad * sq * Math.sin(phi);
            } else {
                const lobe = i % 3, sgn = i % 2 === 0 ? 1 : -1;
                const rL = 0.45 + Math.pow(Math.random(), 0.65) * 0.95;
                const g1 = (Math.random() - 0.5) * 0.45, g2 = (Math.random() - 0.5) * 0.45;
                if (lobe === 0) { pos[i * 3] = sgn * rL; pos[i * 3 + 1] = g1; pos[i * 3 + 2] = g2; }
                else if (lobe === 1) { pos[i * 3] = g1; pos[i * 3 + 1] = sgn * rL; pos[i * 3 + 2] = g2; }
                else { pos[i * 3] = g1; pos[i * 3 + 1] = g2; pos[i * 3 + 2] = sgn * rL; }
            }
        }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        return new THREE.Points(geo, new THREE.PointsMaterial({
            color: colHex, size: 0.036, transparent: true, opacity: 0.82, depthWrite: false, blending: THREE.AdditiveBlending,
        }));
    };
    if (vrState.atomShowCore) grp.add(mkCloud(950, false, 0x38bdf8));
    if (vrState.atomShowValence) grp.add(mkCloud(1400, true, 0xa855f7));
}

function rebuildDigestionZone(t) {
    const grp = vrState.digGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }
    pruneVrInteractables();

    const stages = [
        { name: '1. Stomach',   x: -1.6, col: 0xf97316, rad: 0.42 },
        { name: '2. Duodenum',  x: -0.5, col: 0xeab308, rad: 0.34 },
        { name: '3. Villi Wall',x:  0.6, col: 0x10b981, rad: 0.36 },
        { name: '4. Bloodstream',x: 1.7, col: 0xef4444, rad: 0.38 },
    ];
    stages.forEach((st, idx) => {
        const active = vrState.digStep === idx;
        const m = new THREE.Mesh(
            idx === 2 ? new THREE.ConeGeometry(0.32, 0.72, 14) : new THREE.SphereGeometry(st.rad, 16, 12),
            new THREE.MeshStandardMaterial({
                color: st.col, emissive: st.col, emissiveIntensity: active ? 0.65 : 0.15,
                transparent: true, opacity: active ? 0.92 : 0.48,
            })
        );
        m.position.set(st.x, 0.3, 0);
        m.userData.digIdx = idx;
        grp.add(m);
        vrState.interactables.push(m);
    });
}

function rebuildMechanismZone(t, molData) {
    const grp = vrState.moaGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }

    // Illustrative enzyme/receptor cleft + verified active molecule docked beside (clearly non-predictive educational diagram)
    const targetPocket = new THREE.Mesh(
        new THREE.TorusKnotGeometry(0.55, 0.18, 56, 10),
        new THREE.MeshStandardMaterial({ color: 0xec4899, roughness: 0.38, metalness: 0.2, transparent: true, opacity: 0.85 })
    );
    targetPocket.position.set(-0.55, 0.1, 0);
    grp.add(targetPocket);

    const ligandOrb = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.28, 1),
        new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.55 })
    );
    ligandOrb.position.set(0.42, 0.1, 0);
    grp.add(ligandOrb);
}

function ensureManufacturingZoneLoaded() {
    const grp = vrState.mfgGrp;
    if (!grp || grp.userData.loaded) return;
    grp.userData.loaded = true;
    loadGlbShared('/animations/Virtual_Lab/GLB/Virtual_Pharm_Lab.glb', (gltf) => {
        const root = gltf.scene;
        const b = new THREE.Box3().setFromObject(root);
        const sz = new THREE.Vector3(), ctr = new THREE.Vector3();
        b.getSize(sz); b.getCenter(ctr);
        const sc = 4.6 / Math.max(sz.x, sz.y, sz.z, 0.01);
        root.scale.setScalar(sc);
        root.position.set(-ctr.x * sc, 0.05, -ctr.z * sc);
        grp.add(root);
        if (gltf.animations && gltf.animations.length) {
            vrState.mfgMixer = new THREE.AnimationMixer(root);
            vrState.mfgMixer.clipAction(gltf.animations[0]).play();
        }
    });
}

function rebuildQcZone(t) {
    const grp = vrState.qcGrp;
    if (!grp) return;
    while (grp.children.length) { const c = grp.children[0]; grp.remove(c); disposeObj(c); }

    const bench = new THREE.Mesh(
        new THREE.BoxGeometry(3.4, 0.92, 1.4),
        new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.4, metalness: 0.4 })
    );
    bench.position.y = 0.46;
    grp.add(bench);

    const frame = new THREE.Mesh(
        new THREE.CylinderGeometry(0.42, 0.42, 0.72, 20),
        new THREE.MeshStandardMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.35 })
    );
    frame.position.set(0, 1.28, 0);
    grp.add(frame);

    const sample = new THREE.Mesh(
        new THREE.CylinderGeometry(0.18, 0.18, 0.08, 18),
        new THREE.MeshStandardMaterial({ color: parseInt(MED_ACCENTS[vrState.med].replace('#', ''), 16) || 0x14b8a6 })
    );
    sample.position.set(0, 1.15, 0);
    vrState.qcMovingMesh = sample;
    grp.add(sample);
}

// ============================================================================
// 5. CONTROLLER / RAYCAST / TELEPORTATION / GRAB / WALKTHROUGH
// ============================================================================
function handleRayClick(raycaster) {
    pruneVrInteractables();
    // 1. Spatial 3D console UI click
    const hits = raycaster.intersectObjects(vrState.interactables, false);
    if (hits.length) {
        const h = hits[0];
        const o = h.object;
        if (o.userData.isSpatialConsole && h.uv) {
            const u = h.uv.x, v = h.uv.y;
            const hitBtn = vrState.spatialBtns.find(b => u >= b.u0 && u <= b.u1 && v >= b.v0 && v <= b.v1);
            if (hitBtn && hitBtn.onClick) {
                playVrSpatialCue(560, h.point);
                hitBtn.onClick();
            }
            return true;
        }
        if (o.userData.teleportZoneId) {
            playVrSpatialCue(460, h.point);
            window.vrTeleportZone(o.userData.teleportZoneId);
            return true;
        }
        if (o.userData.selectMedicine) {
            playVrSpatialCue(600, h.point);
            window.vrSelectMedicine(o.userData.selectMedicine);
            return true;
        }
        if (o.userData.vrAtom) {
            const a = o.userData.vrAtom;
            vrState.atomSym = a.symbol;
            vrState.statusText = `Selected Atom: ${a.symbol}#${a.aid} (Z=${a.atomicNumber})`;
            playVrSpatialCue(660, h.point);
            fetchMedMolecules(vrState.med).then(molData => rebuildAtomicZone(molData));
            redrawSpatialConsole();
            return true;
        }
        if (o.userData.digIdx !== undefined) {
            playVrSpatialCue(540, h.point);
            window.vrSetDigestionStage(o.userData.digIdx);
            return true;
        }
    }
    // 2. Floor teleport click
    const fHits = raycaster.intersectObjects(vrState.floorMeshes, false);
    if (fHits.length && fHits[0].point) {
        const pt = fHits[0].point;
        vrState.rig.position.set(
            THREE.MathUtils.clamp(pt.x, -15.5, 15.5),
            0,
            THREE.MathUtils.clamp(pt.z, -17.5, 12.0)
        );
        playVrSpatialCue(440, pt);
        vrState.statusText = `Teleported to (${vrState.rig.position.x.toFixed(1)}, ${vrState.rig.position.z.toFixed(1)})`;
        redrawSpatialConsole();
        return true;
    }
    return false;
}

function setupWebXrControllers() {
    const factory = new XRControllerModelFactory();
    const beamGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, -6)]);
    const beamMat = new THREE.LineBasicMaterial({ color: 0x38bdf8 });

    for (let i = 0; i < 2; i++) {
        const ctrl = vrState.renderer.xr.getController(i);
        const line = new THREE.Line(beamGeo, beamMat);
        ctrl.add(line);
        ctrl.addEventListener('selectstart', () => {
            const mat4 = new THREE.Matrix4().identity().extractRotation(ctrl.matrixWorld);
            const rc = new THREE.Raycaster();
            rc.ray.origin.setFromMatrixPosition(ctrl.matrixWorld);
            rc.ray.direction.set(0, 0, -1).applyMatrix4(mat4);
            handleRayClick(rc);
        });
        ctrl.addEventListener('squeezestart', () => {
            if (!vrState.grabbedObj && vrState.heroAssetGrp) {
                vrState.grabRestoreParent = vrState.heroAssetGrp.parent;
                vrState.grabCtrlIdx = i;
                vrState.grabbedObj = vrState.heroAssetGrp;
                ctrl.attach(vrState.heroAssetGrp);
                const wp = new THREE.Vector3();
                ctrl.getWorldPosition(wp);
                playVrSpatialCue(580, wp);
            }
        });
        ctrl.addEventListener('squeezeend', () => {
            if (vrState.grabbedObj && vrState.grabCtrlIdx === i && vrState.grabRestoreParent) {
                vrState.grabRestoreParent.attach(vrState.grabbedObj);
                vrState.grabbedObj.position.set(0, 1.24, 0);
                vrState.grabbedObj = null;
                vrState.grabCtrlIdx = -1;
                const wp = new THREE.Vector3();
                ctrl.getWorldPosition(wp);
                playVrSpatialCue(390, wp);
            }
        });
        vrState.rig.add(ctrl);
        vrState.controllers.push(ctrl);

        const grip = vrState.renderer.xr.getControllerGrip(i);
        grip.add(factory.createControllerModel(grip));
        vrState.rig.add(grip);
    }
}

// ============================================================================
// 6. INITIALIZATION & RENDER LOOP
// ============================================================================
export function initVrLabSection() {
    checkVrCapability();
    const wrap = document.getElementById('vr-canvas-wrap');
    if (!wrap) return;
    if (vrState.initialized) {
        if (window._currentMedicineName && vrState.med !== window._currentMedicineName) {
            window.vrSelectMedicine(window._currentMedicineName);
        }
        return;
    }
    vrState.initialized = true;

    const w = Math.max(wrap.clientWidth || 720, 320);
    const h = Math.max(wrap.clientHeight || 520, 360);

    vrState.scene = new THREE.Scene();
    vrState.camera = new THREE.PerspectiveCamera(62, w / h, 0.05, 80);
    vrState.rig = new THREE.Group();
    vrState.rig.position.set(0, 0, 2.8);
    vrState.camera.position.set(0, 1.62, 0);
    vrState.rig.add(vrState.camera);
    vrState.scene.add(vrState.rig);

    vrState.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    vrState.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    vrState.renderer.setSize(w, h);
    vrState.renderer.xr.enabled = true;
    vrState.renderer.xr.setReferenceSpaceType('local-floor');
    wrap.appendChild(vrState.renderer.domElement);

    buildLaboratoryArchitecture(vrState.scene);
    ensureSpatialConsole();
    setupWebXrControllers();

    // Desktop Mouse Drag Look & Click Raycast
    const dom = vrState.renderer.domElement;
    let downPt = null;
    dom.addEventListener('pointerdown', (e) => {
        vrState.dragging = true;
        downPt = { x: e.clientX, y: e.clientY };
        vrState.lastPtr = { x: e.clientX, y: e.clientY };
    });
    window.addEventListener('pointermove', (e) => {
        if (!vrState.dragging || !vrState.active || vrState.xrSession) return;
        const dx = e.clientX - vrState.lastPtr.x;
        const dy = e.clientY - vrState.lastPtr.y;
        vrState.lastPtr = { x: e.clientX, y: e.clientY };
        vrState.yaw -= dx * 0.0035;
        vrState.pitch = THREE.MathUtils.clamp(vrState.pitch - dy * 0.0028, -0.75, 0.75);
    });
    dom.addEventListener('pointerup', (e) => {
        vrState.dragging = false;
        if (!downPt || Math.hypot(e.clientX - downPt.x, e.clientY - downPt.y) > 7) return;
        const rect = dom.getBoundingClientRect();
        const ptr = new THREE.Vector2(
            ((e.clientX - rect.left) / rect.width) * 2 - 1,
            -((e.clientY - rect.top) / rect.height) * 2 + 1
        );
        const rc = new THREE.Raycaster();
        rc.setFromCamera(ptr, vrState.camera);
        handleRayClick(rc);
    });

    window.addEventListener('keydown', (e) => { if (vrState.active) vrState.keys[e.code] = true; });
    window.addEventListener('keyup', (e) => { vrState.keys[e.code] = false; });

    new ResizeObserver(() => {
        if (!vrState.renderer || wrap.offsetParent === null) return;
        const nw = wrap.clientWidth, nh = wrap.clientHeight;
        if (!nw || !nh) return;
        vrState.camera.aspect = nw / nh;
        vrState.camera.updateProjectionMatrix();
        vrState.renderer.setSize(nw, nh);
    }).observe(wrap);

    if (window._currentMedicineName && ALL_MEDS.includes(window._currentMedicineName)) {
        vrState.med = window._currentMedicineName;
    }
    refreshAllMedicineZones();

    vrState.renderer.setAnimationLoop((ms) => {
        const vrSec = document.getElementById('vr-section');
        const vis = vrSec && !vrSec.classList.contains('hidden');
        if (!vis && !vrState.xrSession) return;

        const dt = vrState.lastTickMs ? Math.min(0.05, (ms - vrState.lastTickMs) / 1000) : 0.016;
        vrState.lastTickMs = ms;
        vrState.clockPhase += dt;

        // Desktop WASD / Touch Locomotion (disabled inside XR so headset pose controls camera)
        if (!vrState.xrSession) {
            vrState.rig.rotation.y = vrState.yaw;
            vrState.camera.rotation.x = vrState.pitch;

            const fwd = (vrState.keys['KeyW'] || vrState.keys['ArrowUp'] ? 1 : 0)
                      - (vrState.keys['KeyS'] || vrState.keys['ArrowDown'] ? 1 : 0) + vrState.touchMove.f;
            const str = (vrState.keys['KeyD'] || vrState.keys['ArrowRight'] ? 1 : 0)
                      - (vrState.keys['KeyA'] || vrState.keys['ArrowLeft'] ? 1 : 0) + vrState.touchMove.s;
            if (fwd || str) {
                const spd = 4.2 * dt;
                const sinY = Math.sin(vrState.yaw), cosY = Math.cos(vrState.yaw);
                vrState.rig.position.x = THREE.MathUtils.clamp(vrState.rig.position.x + (-sinY * fwd + cosY * str) * spd, -16, 16);
                vrState.rig.position.z = THREE.MathUtils.clamp(vrState.rig.position.z + (-cosY * fwd - sinY * str) * spd, -18, 12.5);
            }
        } else {
            // Quest / WebXR thumbstick comfort locomotion
            const sess = vrState.xrSession;
            for (const src of (sess.inputSources || [])) {
                const gp = src.gamepad;
                if (gp && gp.axes && gp.axes.length >= 4) {
                    const ax = gp.axes[2], az = gp.axes[3];
                    if (Math.abs(ax) > 0.15 || Math.abs(az) > 0.15) {
                        const headDir = new THREE.Vector3();
                        vrState.camera.getWorldDirection(headDir);
                        headDir.y = 0; headDir.normalize();
                        const right = new THREE.Vector3().crossVectors(headDir, new THREE.Vector3(0, 1, 0)).normalize();
                        vrState.rig.position.addScaledVector(headDir, -az * 3.0 * dt);
                        vrState.rig.position.addScaledVector(right, ax * 3.0 * dt);
                    }
                }
            }
            // Live controller-0 floor teleport reticle aiming inside XR
            if (vrState.reticle && vrState.controllers.length && vrState.floorMeshes.length) {
                const c0 = vrState.controllers[0];
                const m4 = new THREE.Matrix4().identity().extractRotation(c0.matrixWorld);
                const aimRc = new THREE.Raycaster();
                aimRc.ray.origin.setFromMatrixPosition(c0.matrixWorld);
                aimRc.ray.direction.set(0, 0, -1).applyMatrix4(m4);
                const fh = aimRc.intersectObjects(vrState.floorMeshes, false);
                if (fh.length && fh[0].point) {
                    vrState.reticle.position.set(fh[0].point.x, 0.025, fh[0].point.z);
                    vrState.reticle.visible = true;
                } else {
                    vrState.reticle.visible = false;
                }
            }
        }
        if (!vrState.xrSession && vrState.reticle) {
            vrState.reticle.visible = false;
        }

        // Smooth ambient zone animations
        if (vrState.heroAssetGrp && vrState.medSpin && !vrState.grabbedObj) vrState.heroAssetGrp.rotation.y += dt * 0.65;
        if (vrState.molGrp) vrState.molGrp.rotation.y += dt * 0.35;
        if (vrState.atomGrp) vrState.atomGrp.rotation.y += dt * 0.45;
        if (vrState.mfgMixer && vrState.mfgPlaying) vrState.mfgMixer.update(dt);
        if (vrState.qcMovingMesh) {
            vrState.qcMovingMesh.position.y = 1.15 + Math.sin(vrState.clockPhase * 3.2) * 0.10;
            vrState.qcMovingMesh.rotation.y += dt * 1.4;
        }

        vrState.renderer.render(vrState.scene, vrState.camera);
    });
}

// ============================================================================
// 7. PUBLIC CONTROLS FOR VR SPATIAL CONSOLE, HEADSET SESSION & DESKTOP HUD
// ============================================================================
window.vrSetActive = function (on) {
    vrState.active = !!on;
    if (on) initVrLabSection();
};

window.vrEnterSession = async function () {
    initVrLabSection();
    if (!vrState.vrSupported || vrState.xrSession) {
        alert(vrState.supportReason);
        return;
    }
    let sess = null;
    try {
        sess = await navigator.xr.requestSession('immersive-vr', {
            optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'],
        });
        await vrState.renderer.xr.setSession(sess);
        vrState.xrSession = sess;
        sess.addEventListener('end', () => {
            vrState.xrSession = null;
            redrawSpatialConsole();
            checkVrCapability();
        });
        redrawSpatialConsole();
        narrateCurrentVrContext();
    } catch (err) {
        vrState.xrSession = null;
        if (sess && typeof sess.end === 'function') sess.end().catch(() => {});
        alert(`Could not enter WebXR VR: ${err.message || err}`);
    }
};

window.vrExitSession = function () {
    if (vrState.xrSession) vrState.xrSession.end();
};

window.vrTeleportZone = function (zoneId) {
    const z = ZONES.find(x => x.id === zoneId) || ZONES[0];
    vrState.zone = z.id;
    if (vrState.rig) {
        vrState.rig.position.set(z.pos[0], 0, z.pos[2]);
        if (!vrState.xrSession) {
            const dx = z.look[0] - z.pos[0], dz = z.look[2] - z.pos[2];
            vrState.yaw = Math.atan2(-dx, -dz);
            vrState.pitch = -0.05;
        }
    }
    vrState.statusText = `Entered ${z.title}`;
    playVrSpatialCue(460, new THREE.Vector3(z.pos[0], 1.2, z.pos[2]));
    redrawSpatialConsole();
    updateDesktopSidebarUI();
    narrateCurrentVrContext();
};

window.vrSelectMedicine = async function (medName) {
    if (!ALL_MEDS.includes(medName)) return;
    vrState.med = medName;
    vrState.molIdx = 0;
    window._currentMedicineName = medName;
    playVrSpatialCue(580, vrState.heroPedestalGrp ? vrState.heroPedestalGrp.position : null);
    await refreshAllMedicineZones();
    narrateCurrentVrContext();
};

window.vrSetAtriumMode = async function (mode) {
    vrState.medMode = mode;
    const twins = await fetchTwinCatalog();
    await rebuildAtriumHeroAsset(twins[vrState.med]);
    redrawSpatialConsole();
};

window.vrAdjustAtriumScale = async function (mult) {
    vrState.medScale = THREE.MathUtils.clamp(vrState.medScale * mult, 0.55, 2.2);
    const twins = await fetchTwinCatalog();
    await rebuildAtriumHeroAsset(twins[vrState.med]);
    redrawSpatialConsole();
};

window.vrToggleMedSpin = function () {
    vrState.medSpin = !vrState.medSpin;
    redrawSpatialConsole();
};

window.vrSetDissectionMode = async function (mode) {
    vrState.dissMode = mode;
    const twins = await fetchTwinCatalog();
    rebuildDissectionZone(twins[vrState.med]);
    redrawSpatialConsole();
};

window.vrCycleDissectionLayer = async function () {
    const order = ['all', 'coating', 'matrix', 'api'];
    vrState.dissLayer = order[(order.indexOf(vrState.dissLayer) + 1) % order.length];
    const twins = await fetchTwinCatalog();
    rebuildDissectionZone(twins[vrState.med]);
    redrawSpatialConsole();
};

window.vrSetMolMode = async function (mode) {
    vrState.molRep = mode;
    const molData = await fetchMedMolecules(vrState.med);
    rebuildMolecularZone(molData);
    redrawSpatialConsole();
};

window.vrNextMoleculeIngredient = async function () {
    const molData = await fetchMedMolecules(vrState.med);
    const n = (molData.activeIngredients || []).length || 1;
    vrState.molIdx = (vrState.molIdx + 1) % n;
    rebuildMolecularZone(molData);
    rebuildAtomicZone(molData);
    redrawSpatialConsole();
    updateDesktopSidebarUI();
};

window.vrNextAtomicElement = async function () {
    const molData = await fetchMedMolecules(vrState.med);
    const mol = (molData.activeIngredients || [])[vrState.molIdx] || {};
    const elems = mol.elements || [{ symbol: 'C' }];
    const idx = Math.max(0, elems.findIndex(e => e.symbol === vrState.atomSym));
    vrState.atomSym = elems[(idx + 1) % elems.length].symbol;
    rebuildAtomicZone(molData);
    redrawSpatialConsole();
};

window.vrToggleAtomicPart = async function (part) {
    if (part === 'core') vrState.atomShowCore = !vrState.atomShowCore;
    else if (part === 'valence') vrState.atomShowValence = !vrState.atomShowValence;
    else { vrState.atomShowCore = true; vrState.atomShowValence = true; }
    const molData = await fetchMedMolecules(vrState.med);
    rebuildAtomicZone(molData);
    redrawSpatialConsole();
};

window.vrSetDigestionStage = async function (idx) {
    vrState.digStep = Math.max(0, Math.min(3, Number(idx) || 0));
    const twins = await fetchTwinCatalog();
    rebuildDigestionZone(twins[vrState.med]);
    redrawSpatialConsole();
    narrateCurrentVrContext();
};

window.vrStepManufacturing = function (delta) {
    vrState.mfgStage = (vrState.mfgStage + Number(delta || 1) + 6) % 6;
    redrawSpatialConsole();
};

window.vrToggleMfgPlay = function () {
    vrState.mfgPlaying = !vrState.mfgPlaying;
    redrawSpatialConsole();
};

window.vrSelectQcTest = async function (testId) {
    vrState.qcTest = testId;
    const twins = await fetchTwinCatalog();
    rebuildQcZone(twins[vrState.med]);
    redrawSpatialConsole();
};

window.vrToggleSpatialConsole = function () {
    if (vrState.spatialMesh) {
        vrState.spatialMesh.visible = !vrState.spatialMesh.visible;
    }
};

window.vrSetTouchWalk = function (fwd, str) {
    vrState.touchMove = { f: fwd || 0, s: str || 0 };
};

window.launchCurrentMedicineInVr = function (medName) {
    if (medName && ALL_MEDS.includes(medName)) {
        vrState.med = medName;
        window._currentMedicineName = medName;
    }
    if (window.switchPageSection) window.switchPageSection('vr');
    setTimeout(() => {
        if (vrState.initialized) window.vrSelectMedicine(vrState.med);
    }, 180);
};

window.testVrAudioAndSpeech = function () {
    const out = document.getElementById('vr-audio-status');
    const cue = playVrSpatialCue(587.33, vrState.heroPedestalGrp ? vrState.heroPedestalGrp.position : null, 0.22);
    const hasSpeech = ('speechSynthesis' in window);
    const voicesCount = hasSpeech ? window.speechSynthesis.getVoices().length : 0;
    if (typeof window.speakSceneNarration === 'function') {
        const z = ZONES.find(x => x.id === vrState.zone) || ZONES[0];
        window.speakSceneNarration(`Audio Check · ${vrState.med}`, `Spatial stereo cue and narration check active for ${vrState.med} in ${z.short}.`);
    }
    const msg = cue
        ? `AudioContext (${cue.state}) · Spatial Stereo Pan=${cue.pan} · Web Speech API=${hasSpeech ? `ready (${voicesCount} voices)` : 'unavailable'}`
        : `AudioContext blocked or unsupported · Web Speech API=${hasSpeech ? `ready (${voicesCount} voices)` : 'unavailable'}`;
    if (out) out.textContent = msg;
    return { cue, hasSpeech, voicesCount, msg };
};
window._vrState = vrState;

function narrateCurrentVrContext() {
    if (typeof window.speakSceneNarration !== 'function') return;
    const z = ZONES.find(x => x.id === vrState.zone) || ZONES[0];
    window.speakSceneNarration(`VR ${z.short} · ${vrState.med}`, getZoneSummaryText());
}

function updateDesktopSidebarUI() {
    const infoEl = document.getElementById('vr-zone-readout');
    if (infoEl) infoEl.textContent = getZoneSummaryText();

    document.querySelectorAll('#vr-med-pills button').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-vrmed') === vrState.med);
    });
    document.querySelectorAll('#vr-zone-pills button').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-vrzone') === vrState.zone);
    });
    const actEl = document.getElementById('vr-zone-actions');
    if (actEl) {
        actEl.innerHTML = '';
        getZoneActionSpecs().forEach(a => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = `btn-gal-ctrl ${a.active ? 'active' : ''}`;
            btn.textContent = a.label;
            btn.onclick = () => a.run();
            actEl.appendChild(btn);
        });
    }
}
