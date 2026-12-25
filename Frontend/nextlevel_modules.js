/* ============================================================================
   NEXT-LEVEL PHARMACEUTICAL INTELLIGENCE MODULES
     - Pharmaceutical Quality Intelligence (Shape, Color Delta-E, Blister Cavities)
     - Digital Twin Studio (Bidirectional 3D <-> Ingredients/Formulas/Data)
     - 7 Interactive Virtual QC Lab Simulations (Educational Parametric Three.js + Charts)
     - Multi-Medicine Shared 3D Laboratory (All 5 Tablets / Strips Together)
     - 11-Stage Pharmaceutical Lifecycle Timeline
     - Grounded AI Research Assistant Q&A
     - Reverse Playback, Screenshot, WebM Recording & Presentation Progress
   ============================================================================ */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader }    from 'three/addons/loaders/GLTFLoader.js';

const ALL_MEDS = ['Acemiz', 'Meftal 250 DT', 'Melecobalamine', 'Montair', 'Zincovit'];
const MED_COLORS = {
    'Acemiz': '#F39221',
    'Meftal 250 DT': '#EAB308',
    'Melecobalamine': '#991B1B',
    'Montair': '#EC4899',
    'Zincovit': '#15803D',
};

function resolveUrl(p) {
    return typeof window.galResolveUrl === 'function' ? window.galResolveUrl(p) : p;
}

function esc(s) {
    return String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

async function getCachedTwinData() {
    if (window._digitalTwinCache) return window._digitalTwinCache;
    const fn = window.cachedJsonFetch || (async u => (await fetch(resolveUrl(u))).json());
    const data = await fn('/api/digital-twin/all');
    window._digitalTwinCache = data;
    return data;
}

// ============================================================================
// 1. PHARMACEUTICAL QUALITY INTELLIGENCE (Shape, Color dE, Blister Missing Cavities)
// ============================================================================
const qiState = { data: null, ctrl: null, lastSig: '' };

window.runQualityIntelligence = async function (file) {
    const card = document.getElementById('cv-workbench-card');
    if (!card || !file) return;
    card.style.display = 'block';
    const sig = `${file.name}:${file.size}:${file.lastModified}`;
    if (sig === qiState.lastSig && qiState.data) {
        if (document.querySelector('#cv-tabs-row .cv-tab-btn.active')?.getAttribute('data-cvtab') === 'qualityintel') {
            window.renderQualityIntelligenceTab();
        }
        return;
    }
    if (qiState.ctrl) qiState.ctrl.abort();
    qiState.ctrl = new AbortController();
    qiState.lastSig = sig;

    try {
        const fd = new FormData();
        fd.append('image', file);
        const res = await fetch(resolveUrl('/api/cv/quality-intelligence'), {
            method: 'POST', body: fd, signal: qiState.ctrl.signal
        });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        qiState.data = await res.json();
        if (document.querySelector('#cv-tabs-row .cv-tab-btn.active')?.getAttribute('data-cvtab') === 'qualityintel') {
            renderQualityIntelligenceTab();
        }
    } catch (err) {
        if (err && err.name === 'AbortError') return;
        const activeTab = document.querySelector('#cv-tabs-row .cv-tab-btn.active')?.getAttribute('data-cvtab');
        if (activeTab === 'qualityintel') {
            const host = document.getElementById('cv-workbench-body');
            if (host) host.innerHTML = `<div class="rejection-alert-box">Quality Intelligence error: ${esc(err.message)}</div>`;
        }
    }
};

window.renderQualityIntelligenceTab = function () {
    const host = document.getElementById('cv-workbench-body');
    const q = qiState.data;
    if (!host) return;
    if (!q) {
        host.innerHTML = '<div style="font-size:0.78rem;color:var(--text-muted);">Upload a tablet or strip photo to run Shape Analysis, CIE Lab Colour ΔE Comparison, and Blister Cavity Occupancy Screening.</div>';
        return;
    }
    const sh = q.shapeAnalysis || {};
    const ca = q.colorAnalysis || {};
    const bl = q.blisterInspection || {};
    const df = q.defectAnalysis || {};
    const td = q.tabletDetection || {};
    const instChips = (td.instances || []).slice(0, 8).map(u =>
        `<span class="q-chip" style="border-left:4px solid ${esc(u.approxColorHex)};">#${u.id}: ${esc(u.approxShape)} · ${esc(u.orientationDeg)}° · ${esc(u.approxColorHex)}</span>`
    ).join('');

    const colBars = (ca.comparisons || []).slice(0, 5).map(c => `
        <div style="display:flex;align-items:center;gap:8px;font-size:0.72rem;margin-bottom:5px;">
            <span style="width:14px;height:14px;border-radius:4px;background:rgb(${c.referenceRgb.join(',')});border:1px solid #475569;flex-shrink:0;"></span>
            <span style="width:112px;font-weight:600;">${esc(c.medicine)}</span>
            <div class="top3-bar-track" style="flex:1;"><div class="top3-bar-fill" style="width:${c.similarityPct}%;"></div></div>
            <span style="width:88px;text-align:right;">ΔE ${esc(c.deltaE)} (${esc(c.similarityPct)}%)</span>
        </div>
    `).join('');

    host.innerHTML = `
        <div class="lowconf-alert-box" style="margin-bottom:10px;font-size:0.72rem;">
            ⚠️ ${esc(q.authenticityDisclaimer)}
        </div>
        <div class="res-two-col" style="gap:10px;margin-bottom:10px;">
            <div class="adme-box">
                <h4>📐 Tablet / Strip Shape Analysis</h4>
                <div><strong>Profile:</strong> ${esc(sh.shapeClassification)}</div>
                <div><strong>Aspect Ratio:</strong> ${esc(sh.aspectRatio)} · <strong>Circularity:</strong> ${esc(sh.circularity)}</div>
                <div><strong>Eccentricity:</strong> ${esc(sh.eccentricity)} · <strong>Solidity:</strong> ${esc(sh.solidity)}</div>
                <h4 style="margin-top:9px;">🔬 Visible Surface Defects</h4>
                <div><strong>Status:</strong> ${esc(df.surfaceStatus)} (${esc(df.irregularityPct)}% anom.)</div>
                <div><strong>Color Uniformity:</strong> ${esc(df.colorUniformityPct)}%</div>
            </div>
            <div class="adme-box">
                <h4>🎨 Foreground Colour Comparison (CIE Lab ΔE)</h4>
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:7px;">
                    <span style="width:18px;height:18px;border-radius:5px;background:${esc(ca.measuredHex)};border:1px solid #fff;"></span>
                    <span>Measured Median: <strong>${esc(ca.measuredHex)}</strong> · Closest: <strong>${esc(ca.closestColorMatch)}</strong></span>
                </div>
                ${colBars}
            </div>
        </div>
        ${td.detectionOverlayDataUrl ? `
        <div class="xai-grid" style="margin-bottom:10px;">
            <div class="xai-img-box">
                <img src="${td.detectionOverlayDataUrl}" alt="Automated tablet and orientation detection overlay" />
                <div class="xai-img-caption">Detected Units: ${esc(td.detectedCount)} · Dominant Orientation: ${esc(td.dominantOrientationDeg)}°</div>
            </div>
            <div class="adme-box">
                <h4>🔍 Automated Tablet &amp; Blister Unit Detection</h4>
                <div><strong>Detected Regions:</strong> ${esc(td.detectedCount)} · <strong>Axis Orientation:</strong> ${esc(td.dominantOrientationDeg)}°</div>
                <div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:6px;">${instChips || '<span style="color:var(--text-muted);">No isolated sub-units resolved.</span>'}</div>
                <div style="margin-top:6px;color:var(--text-muted);font-size:0.71rem;">${esc(td.note)}</div>
            </div>
        </div>` : ''}
        <div class="xai-grid">
            <div class="xai-img-box">
                <img src="${bl.blisterOverlayDataUrl}" alt="Blister pocket & missing cavity screening" />
                <div class="xai-img-caption">Cyan = bright pocket/tablet · Red = dark empty/punched candidate</div>
            </div>
            <div class="adme-box">
                <h4>📦 Blister Packaging &amp; Missing Tablet Screen</h4>
                <div><strong>Filled Pocket Candidates:</strong> ${esc(bl.detectedFilledCandidates)}</div>
                <div><strong>Empty / Punched / Dark Cavity Candidates:</strong> ${esc(bl.detectedMissingOrDarkCavities)}</div>
                <div style="margin-top:6px;color:var(--text-muted);font-size:0.71rem;">${esc(bl.note)}</div>
            </div>
        </div>
    `;
};

// Hook Quality Intelligence tab cleanly into existing switchCvWorkbenchTab
const origSwitchCvTab = window.switchCvWorkbenchTab;
window.switchCvWorkbenchTab = function (tab) {
    if (tab === 'qualityintel') {
        document.querySelectorAll('#cv-tabs-row .cv-tab-btn').forEach(b => {
            b.classList.toggle('active', b.getAttribute('data-cvtab') === 'qualityintel');
        });
        window.renderQualityIntelligenceTab();
        return;
    }
    if (typeof origSwitchCvTab === 'function') origSwitchCvTab(tab);
};

// ============================================================================
// 2. 3D PHARMACEUTICAL LABORATORY SUB-WORKBENCH SWITCHER
// ============================================================================
window.switch3DLabSubView = function (sub) {
    const valid = ['gallery', 'twin', 'virtuallab', 'multimed'];
    const s = valid.includes(sub) ? sub : 'gallery';

    document.querySelectorAll('#lab3d-subnav .res-subtab').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-lab3d') === s);
    });

    // Toggle subviews inside #gallery-section
    const galEls = ['gallery-cards-grid', 'nine-stage-science-hub', 'gallery-stage-panel', 'atomic-explorer-panel'];
    galEls.forEach(id => document.getElementById(id)?.classList.toggle('hidden', s !== 'gallery'));

    document.getElementById('digital-twin-view')?.classList.toggle('hidden', s !== 'twin');
    document.getElementById('virtual-lab-card')?.classList.toggle('hidden', s !== 'virtuallab');
    document.getElementById('multi-med-lab-view')?.classList.toggle('hidden', s !== 'multimed');

    // Only keep gallery loops ticking when s === 'gallery'
    if (window.setGalleryActive) window.setGalleryActive(s === 'gallery');

    if (s === 'twin') initDigitalTwinStudio();
    if (s === 'virtuallab') {
        if (window.initVirtualPharmLab) window.initVirtualPharmLab();
        initVLabSevenSimulations();
    }
    if (s === 'multimed') initMultiMedicineLab();
};

// ============================================================================
// 3. INTERACTIVE DIGITAL TWIN STUDIO (3D + Ingredients + Manufacturing + Simulations Sync)
// ============================================================================
const twinState = {
    initialized: false,
    med: 'Acemiz',
    mode: 'tablet', // 'tablet' | 'strip' | 'cross'
    scene: null, camera: null, renderer: null, controls: null, modelGroup: null,
    mixer: null, rafId: 0, lastMs: 0, loadTok: 0,
};

async function initDigitalTwinStudio() {
    const med = (window._currentMedicineName && ALL_MEDS.includes(window._currentMedicineName))
        ? window._currentMedicineName : twinState.med;
    await window.selectDigitalTwinMedicine(med);
}

window.selectDigitalTwinMedicine = async function (medName) {
    if (!ALL_MEDS.includes(medName)) return;
    twinState.med = medName;
    window._currentMedicineName = medName;
    if (window.updateTabletColor) window.updateTabletColor(medName);

    const payload = await getCachedTwinData();
    const twin = payload.twins[medName];
    if (!twin) return;

    document.querySelectorAll('#twin-med-pills .med-pill-btn').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-med') === medName);
    });

    ensureDigitalTwinThree();
    loadTwinThreeModel(twin, twinState.mode);
    renderTwinSyncedPanel(twin, payload.note);
};

window.setDigitalTwinModelMode = async function (mode) {
    twinState.mode = mode;
    document.querySelectorAll('#twin-mode-row .btn-gal-ctrl').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-twinmode') === mode || b.getAttribute('data-tmode') === mode);
    });
    const payload = await getCachedTwinData();
    const twin = payload.twins[twinState.med];
    if (twin) loadTwinThreeModel(twin, mode);
};

function ensureDigitalTwinThree() {
    if (twinState.initialized) { startTwinLoop(); return; }
    const wrap = document.getElementById('twin-canvas-wrap');
    if (!wrap) return;
    twinState.initialized = true;

    twinState.scene = new THREE.Scene();
    twinState.scene.background = new THREE.Color(0x0b1322);
    twinState.camera = new THREE.PerspectiveCamera(40, Math.max(1, wrap.clientWidth) / 360, 0.05, 100);
    twinState.camera.position.set(0.3, 1.4, 4.4);
    twinState.renderer = new THREE.WebGLRenderer({ antialias: true });
    twinState.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    twinState.renderer.setSize(wrap.clientWidth || 540, 360);
    wrap.appendChild(twinState.renderer.domElement);

    twinState.controls = new OrbitControls(twinState.camera, twinState.renderer.domElement);
    twinState.controls.enableDamping = true;
    twinState.modelGroup = new THREE.Group();
    twinState.scene.add(twinState.modelGroup);

    twinState.scene.add(new THREE.AmbientLight(0xffffff, 0.9));
    const k = new THREE.DirectionalLight(0xfffaf0, 2.3); k.position.set(4, 7, 5); twinState.scene.add(k);
    const r = new THREE.DirectionalLight(0x38bdf8, 1.1); r.position.set(-5, 3, -4); twinState.scene.add(r);

    new ResizeObserver(() => {
        if (!twinState.renderer || wrap.offsetParent === null) return;
        twinState.camera.aspect = Math.max(1, wrap.clientWidth) / 360;
        twinState.camera.updateProjectionMatrix();
        twinState.renderer.setSize(wrap.clientWidth, 360);
    }).observe(wrap);
    startTwinLoop();
}

function startTwinLoop() {
    if (twinState.rafId) return;
    function tick(ms) {
        const view = document.getElementById('digital-twin-view');
        const gal = document.getElementById('gallery-section');
        if (!view || view.classList.contains('hidden') || !gal || gal.classList.contains('hidden')) {
            twinState.rafId = 0;
            return;
        }
        twinState.rafId = requestAnimationFrame(tick);
        const dt = twinState.lastMs ? Math.min(0.05, (ms - twinState.lastMs) / 1000) : 0.016;
        twinState.lastMs = ms;
        if (twinState.mixer) twinState.mixer.update(dt);
        else if (twinState.modelGroup) twinState.modelGroup.rotation.y += 0.008;
        if (twinState.controls) twinState.controls.update();
        if (twinState.renderer) twinState.renderer.render(twinState.scene, twinState.camera);
    }
    twinState.rafId = requestAnimationFrame(tick);
}

function loadTwinThreeModel(twin, mode) {
    if (!twinState.modelGroup) return;
    const tok = ++twinState.loadTok;
    while (twinState.modelGroup.children.length) {
        const ch = twinState.modelGroup.children[0];
        twinState.modelGroup.remove(ch);
        if (window.disposeObject3D) window.disposeObject3D(ch);
    }
    twinState.mixer = null;

    const url = mode === 'strip' ? twin.models.stripGlb : (mode === 'cross' ? twin.models.crossSectionGlb : twin.models.tabletGlb);
    const loader = twinState._loader || (twinState._loader = new GLTFLoader());
    const onLoaded = (gltf) => {
        if (tok !== twinState.loadTok) {
            if (window.disposeObject3D && gltf && gltf.scene) window.disposeObject3D(gltf.scene);
            return;
        }
        const root = gltf.scene;
        const box = new THREE.Box3().setFromObject(root);
        const sz = new THREE.Vector3(), ctr = new THREE.Vector3();
        box.getSize(sz); box.getCenter(ctr);
        const maxD = Math.max(sz.x, sz.y, sz.z, 0.001);
        const sc = (mode === 'strip' ? 3.2 : 2.35) / maxD;
        root.scale.setScalar(sc);
        root.position.sub(ctr.multiplyScalar(sc));
        twinState.modelGroup.add(root);
        twinState.modelGroup.rotation.set(0.25, 0, 0);
        if (mode === 'cross' && gltf.animations && gltf.animations.length) {
            twinState.mixer = new THREE.AnimationMixer(root);
            const act = twinState.mixer.clipAction(gltf.animations[0]);
            act.time = gltf.animations[0].duration * 0.45;
            act.play();
        }
        startTwinLoop();
    };
    if (window.sharedLoadGlb) {
        window.sharedLoadGlb(url, loader, onLoaded);
    } else {
        loader.load(resolveUrl(url), onLoaded);
    }
}

window.selectTwinActiveIngredient = async function (idx) {
    twinState.selectedIngIdx = Number(idx) || 0;
    const payload = await getCachedTwinData();
    const twin = payload.twins[twinState.med];
    if (twin) renderTwinSyncedPanel(twin, payload.note);
};

window.jumpTwinToMolecule = function (medName, molIdx) {
    window.switch3DLabSubView('gallery');
    setTimeout(() => {
        if (window.selectGalleryMedicine) window.selectGalleryMedicine(medName, false);
        setTimeout(() => {
            if (window.selectExplorerMolecule) window.selectExplorerMolecule(molIdx);
            document.getElementById('atomic-explorer-panel')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 260);
    }, 150);
};

function renderTwinSyncedPanel(twin, geomNote) {
    const infoEl = document.getElementById('twin-synced-info');
    if (!infoEl) return;
    const tg = twin.twinGeometry;
    const safeMed = esc(twin.medicine).replace(/'/g, "\\'");
    const mols = twin.activeMolecules || [];
    const selIdx = Math.min(twinState.selectedIngIdx || 0, Math.max(0, mols.length - 1));
    const selMol = mols[selIdx];
    const moa = twin.mechanismOfAction || {};

    infoEl.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
            <div>
                <h3 style="margin:0;color:var(--navy);">${esc(twin.medicine)} — Digital Twin Profile</h3>
                <div style="font-size:0.75rem;color:var(--text-muted);">${esc(twin.brandName)} · ${esc(twin.category)}</div>
            </div>
            <span class="q-chip">Synced: Geometry ↔ Chemistry ↔ Lab ↔ Safety</span>
        </div>

        <div class="adme-cards-grid" style="margin-bottom:10px;">
            <div class="adme-box">
                <h4>📏 3D Tablet &amp; Blister Twin</h4>
                <div><strong>Geometry:</strong> ${esc(tg.shape)}</div>
                <div><strong>Proportional 3D Ratio:</strong> ${esc(tg.lengthMm)} × ${esc(tg.widthMm)} × ${esc(tg.thickMm)} (L×W×T units)</div>
                <div><strong>Strip Layout:</strong> ${esc(tg.tabsPerStrip)} tabs (${esc(tg.stripLayout)})</div>
            </div>
            <div class="adme-box">
                <h4>🧪 Click Active Ingredient to Sync</h4>
                <div style="display:flex;flex-direction:column;gap:5px;">
                ${mols.map((m, i) => `
                    <button type="button" class="med-pill-btn ${i === selIdx ? 'active' : ''}" style="text-align:left;padding:6px 9px;border-radius:8px;" onclick="window.selectTwinActiveIngredient(${i})">
                        <strong style="color:${i === selIdx ? '#fff' : esc(m.moleculeColorHex)};">● ${esc(m.shortLabel)}</strong> (${esc(m.strength)})<br/>
                        <span style="font-size:0.69rem;opacity:0.9;">${esc(m.formula)} · ${esc(m.molecularWeight)} (${esc(m.atomCount)} atoms)</span>
                    </button>
                `).join('')}
                </div>
            </div>
            <div class="adme-box">
                <h4>🏭 Lifecycle &amp; Lab Links</h4>
                <div><strong>Formulation:</strong> ${esc(twin.dosageForm)}</div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;">
                    <button type="button" class="btn-mini primary" onclick="window.switch3DLabSubView('virtuallab');window.selectVLabSimMed('${safeMed}')">🧪 Run QC Sims</button>
                    <button type="button" class="btn-mini" onclick="window.switch3DLabSubView('gallery');window.selectGalleryAnimation('${safeMed}','Manufacturing')">🏭 Manufacturing</button>
                    <button type="button" class="btn-mini" onclick="window.downloadScientificPdf('${safeMed}')">📄 Export PDF</button>
                </div>
            </div>
        </div>
        ${selMol ? `
        <div class="adme-box" style="margin-bottom:8px;border-left:4px solid ${esc(selMol.moleculeColorHex)};background:rgba(2,132,199,0.06);">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:4px;">
                <h4 style="margin:0;">🔗 Linked Dossier: ${esc(selMol.name)}</h4>
                <button type="button" class="btn-mini primary" onclick="window.jumpTwinToMolecule('${safeMed}', ${selIdx})">🌌 Open Molecule &amp; Atom Cloud</button>
            </div>
            <div><strong>Formula &amp; MW:</strong> <code>${esc(selMol.formula)}</code> · ${esc(selMol.molecularWeight)} · <strong>Role:</strong> ${esc(selMol.purpose)}</div>
            <div><strong>Elements Present:</strong> ${(selMol.elements || []).map(e => `${esc(e.symbol)} (Z=${esc(e.atomicNumber)}) × ${esc(e.count)}`).join(' · ')}</div>
            <div><strong>Mechanism &amp; Targets:</strong> ${esc(moa.biologicalEffect || 'See 9-Stage Mechanism Explorer')} (${esc((moa.targets || []).slice(0, 2).join('; '))})</div>
        </div>` : ''}
        <div style="font-size:0.71rem;color:var(--text-muted);">ℹ️ ${esc(geomNote)}</div>
    `;
}

// ============================================================================
// 4. INTERACTIVE VIRTUAL LAB — 7 EDUCATIONAL QC TEST SIMULATIONS
// ============================================================================
const QC_SIMS = [
    { id: 'disintegration', name: '1. Disintegration Test',   unit: 's',   p1Label: 'Basket Rate (cycles/min)', p1Min: 20, p1Max: 40, p1Def: 30, p2Label: 'Medium Temp (°C)', p2Min: 25, p2Max: 42, p2Def: 37 },
    { id: 'dissolution',    name: '2. Dissolution Test',      unit: '%',   p1Label: 'Paddle Speed (RPM)',       p1Min: 25, p1Max: 100,p1Def: 50, p2Label: 'Medium pH (1.2 Acid ↔ 6.8 Intestine)', p2Min: 1.2, p2Max: 7.2, p2Def: 6.8, p2Step: 0.2 },
    { id: 'hardness',       name: '3. Hardness Test',         unit: 'N',   p1Label: 'Target Platen Force (N)',  p1Min: 30, p1Max: 180,p1Def: 95, p2Label: 'Compression Ramp (N/s)', p2Min: 5, p2Max: 30, p2Def: 15 },
    { id: 'friability',     name: '4. Friability Test',       unit: '%',   p1Label: 'Drum Speed (RPM)',         p1Min: 15, p1Max: 40, p1Def: 25, p2Label: 'Revolutions', p2Min: 20, p2Max: 120, p2Def: 100 },
    { id: 'weight',         name: '5. Weight Variation Test', unit: 'tabs',p1Label: 'Sample Count',             p1Min: 10, p1Max: 20, p1Def: 15, p2Label: 'Simulated Blend Spread (% RSD)', p2Min: 1, p2Max: 8, p2Def: 2.5, p2Step: 0.5 },
    { id: 'thickness',      name: '6. Tablet Thickness Gauge',unit: 'mm',  p1Label: 'Caliper Jaw Span (×)',     p1Min: 0.5,p1Max: 1.5,p1Def: 1.0,p2Label: 'Tolerance Window (%)', p2Min: 1, p2Max: 10, p2Def: 5 },
    { id: 'coating',        name: '7. Coating Inspection',    unit: '°',   p1Label: 'Grazing Light Angle (°)',  p1Min: 15, p1Max: 85, p1Def: 42, p2Label: 'Stage Rotation Speed', p2Min: 0.2, p2Max: 2.5, p2Def: 1.0, p2Step: 0.1 },
];

const qcState = {
    initialized: false,
    simId: 'disintegration',
    med: 'Acemiz',
    p1: 30, p2: 37,
    scene: null, camera: null, renderer: null, appGroup: null,
    movingA: null, movingB: null, particles: [], tabletMesh: null,
    rafId: 0, phase: 0,
};

function initVLabSevenSimulations() {
    const pills = document.getElementById('qc-sim-pills');
    const medSel = document.getElementById('qc-sim-med-select');
    if (medSel) medSel.value = qcState.med;
    if (pills) {
        pills.innerHTML = QC_SIMS.map(s =>
            `<button type="button" class="cv-tab-btn ${s.id === qcState.simId ? 'active' : ''}" onclick="window.selectQcSimulation('${s.id}')">${esc(s.name)}</button>`
        ).join('');
    }
    ensureQcThree();
    updateQcParamControls();
    rebuildQcApparatusGeometry();
    evaluateQcSimOutputs();
}

window.selectVLabSimMed = function (med) {
    if (ALL_MEDS.includes(med)) qcState.med = med;
    const sel = document.getElementById('qc-sim-med-select');
    if (sel) sel.value = qcState.med;
    rebuildQcApparatusGeometry();
    evaluateQcSimOutputs();
};

window.selectQcSimulation = function (simId) {
    qcState.simId = simId;
    const cfg = QC_SIMS.find(s => s.id === simId) || QC_SIMS[0];
    qcState.p1 = cfg.p1Def;
    qcState.p2 = cfg.p2Def;
    document.querySelectorAll('#qc-sim-pills .cv-tab-btn').forEach(b => {
        b.classList.toggle('active', b.getAttribute('onclick').includes(`'${simId}'`));
    });
    updateQcParamControls();
    rebuildQcApparatusGeometry();
    evaluateQcSimOutputs();
};

window.onQcParamChange = function () {
    qcState.p1 = Number(document.getElementById('qc-p1-slider')?.value || 30);
    qcState.p2 = Number(document.getElementById('qc-p2-slider')?.value || 37);
    const l1 = document.getElementById('qc-p1-val'); if (l1) l1.textContent = String(qcState.p1);
    const l2 = document.getElementById('qc-p2-val'); if (l2) l2.textContent = String(qcState.p2);
    evaluateQcSimOutputs();
};

function updateQcParamControls() {
    const cfg = QC_SIMS.find(s => s.id === qcState.simId) || QC_SIMS[0];
    const lbl1 = document.getElementById('qc-p1-label'); const s1 = document.getElementById('qc-p1-slider'); const v1 = document.getElementById('qc-p1-val');
    const lbl2 = document.getElementById('qc-p2-label'); const s2 = document.getElementById('qc-p2-slider'); const v2 = document.getElementById('qc-p2-val');
    if (lbl1) lbl1.textContent = cfg.p1Label;
    if (s1) { s1.min = cfg.p1Min; s1.max = cfg.p1Max; s1.step = cfg.p1Step || 1; s1.value = qcState.p1; }
    if (v1) v1.textContent = String(qcState.p1);
    if (lbl2) lbl2.textContent = cfg.p2Label;
    if (s2) { s2.min = cfg.p2Min; s2.max = cfg.p2Max; s2.step = cfg.p2Step || 1; s2.value = qcState.p2; }
    if (v2) v2.textContent = String(qcState.p2);
}

function ensureQcThree() {
    if (qcState.initialized) { startQcLoop(); return; }
    const wrap = document.getElementById('qc-sim-canvas-wrap');
    if (!wrap) return;
    qcState.initialized = true;
    qcState.scene = new THREE.Scene();
    qcState.scene.background = new THREE.Color(0x0b1322);
    qcState.camera = new THREE.PerspectiveCamera(42, Math.max(1, wrap.clientWidth) / 300, 0.05, 60);
    qcState.camera.position.set(0.0, 1.5, 4.2);
    qcState.renderer = new THREE.WebGLRenderer({ antialias: true });
    qcState.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    qcState.renderer.setSize(wrap.clientWidth || 440, 300);
    wrap.appendChild(qcState.renderer.domElement);
    const ctrl = new OrbitControls(qcState.camera, qcState.renderer.domElement);
    ctrl.enableDamping = true;

    qcState.appGroup = new THREE.Group();
    qcState.scene.add(qcState.appGroup);
    qcState.scene.add(new THREE.AmbientLight(0xffffff, 0.9));
    const dl = new THREE.DirectionalLight(0xfffaf0, 2.2); dl.position.set(4, 6, 5); qcState.scene.add(dl);
    const rl = new THREE.DirectionalLight(0x38bdf8, 1.2); rl.position.set(-4, 3, -3); qcState.scene.add(rl);

    new ResizeObserver(() => {
        if (!qcState.renderer || wrap.offsetParent === null) return;
        qcState.camera.aspect = Math.max(1, wrap.clientWidth) / 300;
        qcState.camera.updateProjectionMatrix();
        qcState.renderer.setSize(wrap.clientWidth, 300);
    }).observe(wrap);
    startQcLoop();
}

function makeTabletGeoForMed(med) {
    const md = (window.MEDICINE_DATA && window.MEDICINE_DATA[med]) || { tabletColor: 0xF39221 };
    const colHex = md.tabletColor || 0xF39221;
    const isRound = med === 'Montair' || med === 'Zincovit';
    const geo = isRound
        ? new THREE.CylinderGeometry(0.45, 0.45, 0.22, 32)
        : new THREE.CapsuleGeometry(0.24, med === 'Melecobalamine' ? 0.30 : 0.56, 8, 24);
    const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: colHex, roughness: 0.28, metalness: 0.05 }));
    if (!isRound) mesh.rotation.z = Math.PI / 2;
    return mesh;
}

function rebuildQcApparatusGeometry() {
    if (!qcState.appGroup) return;
    while (qcState.appGroup.children.length) qcState.appGroup.remove(qcState.appGroup.children[0]);
    qcState.movingA = null; qcState.movingB = null; qcState.particles = []; qcState.tabletMesh = null;

    const steelMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.85, roughness: 0.2 });
    const glassMat = new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.22, roughness: 0.1 });
    const tab = makeTabletGeoForMed(qcState.med);
    qcState.tabletMesh = tab;

    const s = qcState.simId;
    if (s === 'disintegration' || s === 'dissolution') {
        const vessel = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 1.8, 36, 1, true), glassMat);
        qcState.appGroup.add(vessel);
        const rig = new THREE.Group();
        const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.9, 16), steelMat);
        rod.position.y = 0.3;
        rig.add(rod);
        if (s === 'dissolution') {
            const paddle = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.32, 0.05), steelMat);
            paddle.position.y = -0.35;
            rig.add(paddle);
            tab.position.set(0, -0.78, 0);
        } else {
            const basket = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.04, 12, 32), steelMat);
            basket.rotation.x = Math.PI / 2;
            basket.position.y = -0.45;
            rig.add(basket);
            tab.position.set(0, -0.45, 0);
            rig.add(tab);
        }
        if (s === 'dissolution') qcState.appGroup.add(tab);
        qcState.appGroup.add(rig);
        qcState.movingA = rig;
        for (let i = 0; i < 16; i++) {
            const pt = new THREE.Mesh(new THREE.OctahedronGeometry(0.055), new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0284c7, emissiveIntensity: 0.8 }));
            pt.userData.ang = (i / 16) * Math.PI * 2;
            pt.userData.r = 0.25 + (i % 4) * 0.20;
            pt.userData.y0 = -0.7 + (i % 5) * 0.24;
            qcState.appGroup.add(pt);
            qcState.particles.push(pt);
        }
    } else if (s === 'hardness' || s === 'thickness') {
        qcState.appGroup.add(tab);
        const jawL = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.65, 0.55), steelMat);
        const jawR = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.65, 0.55), steelMat);
        jawL.position.x = -0.95; jawR.position.x = 0.95;
        qcState.appGroup.add(jawL, jawR);
        qcState.movingA = jawL; qcState.movingB = jawR;
    } else if (s === 'friability') {
        const drum = new THREE.Group();
        const cyl = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 0.45, 36), glassMat);
        cyl.rotation.x = Math.PI / 2;
        const baffle = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.65, 0.42), steelMat);
        baffle.position.set(0.45, 0.35, 0);
        drum.add(cyl, baffle, tab);
        tab.position.set(-0.35, -0.55, 0);
        qcState.appGroup.add(drum);
        qcState.movingA = drum;
    } else if (s === 'weight') {
        const pan = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 0.95, 0.12, 36), steelMat);
        pan.position.y = -0.35;
        qcState.appGroup.add(pan, tab);
        tab.position.y = -0.10;
        qcState.movingA = pan;
    } else {
        // Coating inspection optical scanner
        qcState.appGroup.add(tab);
        const beam = new THREE.Mesh(new THREE.ConeGeometry(0.75, 1.2, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.28, wireframe: true }));
        beam.position.y = 0.62;
        qcState.appGroup.add(beam);
        qcState.movingA = beam;
    }
    startQcLoop();
}

function startQcLoop() {
    if (qcState.rafId) return;
    function tick() {
        const vcard = document.getElementById('virtual-lab-card');
        const gal = document.getElementById('gallery-section');
        if (!vcard || vcard.classList.contains('hidden') || !gal || gal.classList.contains('hidden')) {
            qcState.rafId = 0;
            return;
        }
        qcState.rafId = requestAnimationFrame(tick);
        qcState.phase += 0.03;
        const s = qcState.simId;

        if (s === 'disintegration' && qcState.movingA) {
            qcState.movingA.position.y = Math.sin(qcState.phase * (qcState.p1 / 18.0)) * 0.28;
        } else if (s === 'dissolution' && qcState.movingA) {
            qcState.movingA.rotation.y += (qcState.p1 / 50.0) * 0.06;
        } else if ((s === 'hardness' || s === 'thickness') && qcState.movingA && qcState.movingB) {
            const pinch = s === 'hardness'
                ? Math.min(0.45, (qcState.p1 / 180.0) * 0.42)
                : (0.45 - Math.abs(Math.sin(qcState.phase * 0.5)) * 0.16);
            qcState.movingA.position.x = -0.95 + pinch;
            qcState.movingB.position.x = 0.95 - pinch;
        } else if (s === 'friability' && qcState.movingA) {
            qcState.movingA.rotation.z -= (qcState.p1 / 25.0) * 0.035;
        } else if (s === 'coating' && qcState.tabletMesh) {
            qcState.tabletMesh.rotation.y += qcState.p2 * 0.025;
            if (qcState.movingA) qcState.movingA.rotation.y -= 0.02;
        }
        qcState.particles.forEach((pt, idx) => {
            pt.userData.ang += 0.025 * (qcState.p1 / 35.0);
            pt.position.set(pt.userData.r * Math.cos(pt.userData.ang), pt.userData.y0 + Math.sin(qcState.phase + idx) * 0.08, pt.userData.r * Math.sin(pt.userData.ang));
        });
        if (qcState.renderer) qcState.renderer.render(qcState.scene, qcState.camera);
    }
    qcState.rafId = requestAnimationFrame(tick);
}

function evaluateQcSimOutputs() {
    const out = document.getElementById('qc-sim-readout');
    const cvs = document.getElementById('qc-sim-chart');
    if (!out || !cvs) return;
    const med = qcState.med;
    const s = qcState.simId;
    const isDispersible = med === 'Meftal 250 DT';
    const isBilayerUncoated = med === 'Montair';
    const isGlazed = med === 'Zincovit' || med === 'Melecobalamine';

    let headline = '', detail = '', ys = [], xs = [], yLbl = '';
    if (s === 'disintegration') {
        const baseSec = isDispersible ? 35 : (isBilayerUncoated ? 90 : (isGlazed ? 260 : 185));
        const speedFactor = 30.0 / Math.max(15, qcState.p1);
        const tempFactor = 37.0 / Math.max(20, qcState.p2);
        const simSec = Math.round(baseSec * speedFactor * tempFactor);
        headline = `Conceptual Disintegration Time: ~${simSec} s (${(simSec / 60).toFixed(1)} min)`;
        detail = isDispersible
            ? 'Uncoated dispersible matrix is engineered to break down rapidly in water without an outer polymer barrier.'
            : (isBilayerUncoated ? 'Uncoated bilayer core hydrates faster than film/sugar-coated tablets.' : 'Outer coat hydrates first before core disintegrants swell.');
        xs = [0, 0.25, 0.5, 0.75, 1.0].map(t => `${Math.round(t * simSec)}s`);
        ys = [0, 18, 52, 86, 100]; yLbl = '% Disintegrated';
    } else if (s === 'dissolution') {
        const isWeakAcid = med === 'Acemiz' || med === 'Meftal 250 DT';
        const phBoost = isWeakAcid ? (qcState.p2 >= 6.0 ? 1.0 : 0.42) : 0.92;
        const rpmBoost = Math.min(1.15, 0.72 + qcState.p1 / 180.0);
        const rel45 = Math.min(99, Math.round(88 * phBoost * rpmBoost));
        headline = `Conceptual 45-min Release @ pH ${qcState.p2}: ~${rel45}%`;
        detail = isWeakAcid && qcState.p2 < 5.0
            ? 'Conceptual acid sensitivity: weakly acidic NSAIDs show lower solubility at low gastric pH vs alkaline intestinal pH ~6.8.'
            : 'Agitation speed and neutral intestinal pH accelerate convective dissolution around suspended drug particles.';
        xs = ['5m', '15m', '30m', '45m', '60m'];
        ys = [0.22, 0.52, 0.80, 0.94, 1.0].map(k => Math.min(100, Math.round(rel45 * k))); yLbl = '% Released';
    } else if (s === 'hardness') {
        const refRange = isDispersible ? 65 : (isBilayerUncoated ? 85 : 110);
        const status = qcState.p1 < refRange * 0.7 ? 'Under Threshold (Intact Core)' : (qcState.p1 <= refRange * 1.1 ? 'Peak Diametral Stress Zone' : 'Exceeds Conceptual Breakpoint');
        headline = `Applied Platen Force: ${qcState.p1} N · ${status}`;
        detail = 'Illustrates diametral compression tension across a cylindrical or oblong tablet compact; exact commercial hardness specs are manufacturer-proprietary.';
        xs = ['20%', '40%', '60%', '80%', '100%'];
        ys = [0.2, 0.4, 0.6, 0.8, 1.0].map(f => Math.round(qcState.p1 * f)); yLbl = 'Force (N)';
    } else if (s === 'friability') {
        const edgeWear = Math.min(2.2, ((qcState.p1 / 25.0) * (qcState.p2 / 100.0) * (isDispersible ? 0.68 : (isBilayerUncoated ? 0.52 : 0.24))));
        headline = `Conceptual Edge Attrition: ~${edgeWear.toFixed(2)}% after ${qcState.p2} revs`;
        detail = isDispersible ? 'Uncoated dispersible tablets generally show higher edge friability than film/sugar-coated tablets.' : 'Coated shells protect tablet edges against mechanical abrasion.';
        xs = ['20%', '40%', '60%', '80%', '100%'];
        ys = [0.2, 0.4, 0.65, 0.85, 1.0].map(k => Number((edgeWear * k).toFixed(2))); yLbl = '% Loss Index';
    } else if (s === 'weight') {
        const n = Math.round(qcState.p1);
        const rsd = qcState.p2;
        const devs = Array.from({ length: n }, (_, i) => Number((Math.sin(i * 1.9 + med.length) * rsd * 1.25).toFixed(2)));
        const maxDev = Math.max(...devs.map(d => Math.abs(d)));
        headline = `Simulated ${n}-Tablet Batch Max Deviation: ±${maxDev.toFixed(2)}% (Nominal 0%)`;
        detail = `Illustrates mass consistency distribution across ${n} dosage units at ${rsd}% simulated RSD.`;
        xs = devs.slice(0, 8).map((_, i) => `T${i + 1}`);
        ys = devs.slice(0, 8).map(d => Math.abs(d)); yLbl = '|% Dev|';
    } else if (s === 'thickness') {
        const twin = window._digitalTwinCache?.twins?.[med]?.twinGeometry || { lengthMm: 14, widthMm: 7, thickMm: 4.4 };
        const measT = (twin.thickMm * qcState.p1).toFixed(2);
        const inTol = Math.abs(qcState.p1 - 1.0) * 100 <= qcState.p2;
        headline = `3D Model Scaled Thickness: ${measT} prop. units (${inTol ? 'Within ±' + qcState.p2 + '% Span' : 'Outside Tolerance Window'})`;
        detail = `Based on proportional 3D mesh dimensions (${twin.lengthMm} × ${twin.widthMm} × ${twin.thickMm} model ratio).`;
        xs = ['Length', 'Width', 'Thickness', 'Scaled T'];
        ys = [twin.lengthMm, twin.widthMm, twin.thickMm, Number(measT)]; yLbl = 'Units';
    } else {
        const surfMap = {
            'Acemiz': 'Smooth Orange Film Coat (Sunset Yellow FCF + TiO2)',
            'Meftal 250 DT': 'Porous Uncoated Pale-Yellow Dispersible Matte',
            'Melecobalamine': 'High-Gloss Deep-Red Light-Shielding Sugar Coat',
            'Montair': 'Two-Tone Uncoated Bilayer Seam (Pink-Peach / Off-White)',
            'Zincovit': 'Glazed Dark-Green Polymer + Carnauba Wax Shell',
        };
        headline = `Surface Profile (${med}): ${surfMap[med] || 'Verified Coating'}`;
        detail = `Grazing light inspection at ${qcState.p1}° specular incidence highlights coating sheen and bilayer/edge uniformity.`;
        xs = ['15°', '35°', '55°', '75°'];
        ys = [28, 65, 92, 48]; yLbl = 'Specular Index';
    }

    out.innerHTML = `
        <div style="font-size:0.84rem;font-weight:700;color:#0284c7;">${esc(headline)}</div>
        <div style="font-size:0.75rem;color:var(--text-muted);margin-top:3px;">${esc(detail)}</div>
    `;

    const ctx = cvs.getContext('2d');
    const W = cvs.width, H = cvs.height;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#0b1322'; ctx.fillRect(0, 0, W, H);
    if (ys.length) {
        const maxY = Math.max(10, ...ys) * 1.15;
        const padL = 38, padR = 14, padT = 18, padB = 26;
        const pw = W - padL - padR, ph = H - padT - padB;
        const bw = Math.min(30, pw / (ys.length * 1.6));
        ys.forEach((v, i) => {
            const x = padL + i * (pw / ys.length) + 8;
            const bh = (v / maxY) * ph;
            ctx.fillStyle = '#38bdf8';
            ctx.fillRect(x, padT + ph - bh, bw, bh);
            ctx.fillStyle = '#e2e8f0'; ctx.font = '9px Poppins, Arial';
            ctx.fillText(String(v), x, padT + ph - bh - 3);
            ctx.fillStyle = '#94a3b8';
            ctx.fillText(xs[i] || '', x, H - 8);
        });
        ctx.fillStyle = '#7dd3fc'; ctx.font = '9px Poppins, Arial'; ctx.fillText(yLbl, 4, 12);
    }
}

// ============================================================================
// 5. MULTI-MEDICINE SHARED 3D LABORATORY (ALL 5 MEDICINES SIDE BY SIDE)
// ============================================================================
const multiState = {
    initialized: false,
    mode: 'tablet', // 'tablet' | 'strip'
    isolatedMed: 'ALL',
    scene: null, camera: null, renderer: null, controls: null,
    rootGroup: null, slots: {}, raycaster: new THREE.Raycaster(), pointer: new THREE.Vector2(),
    rafId: 0,
};

async function initMultiMedicineLab() {
    const data = await getCachedTwinData();
    ensureMultiThree(data.twins);
    renderMultiMedDetails(data.twins);
}

window.setMultiMedMode = async function (mode) {
    multiState.mode = mode === 'strip' ? 'strip' : 'tablet';
    document.getElementById('mm-btn-tablet')?.classList.toggle('active', multiState.mode === 'tablet');
    document.getElementById('mm-btn-strip')?.classList.toggle('active', multiState.mode === 'strip');
    const data = await getCachedTwinData();
    loadAllFiveModelsInSharedScene(data.twins);
};

window.isolateMultiMedicine = async function (medName) {
    multiState.isolatedMed = medName || 'ALL';
    document.querySelectorAll('#mm-pills-row .med-pill-btn').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-mm') === multiState.isolatedMed);
    });
    Object.entries(multiState.slots).forEach(([name, grp]) => {
        const show = multiState.isolatedMed === 'ALL' || name === multiState.isolatedMed;
        grp.visible = show;
        grp.scale.setScalar(multiState.isolatedMed === name ? 1.35 : 1.0);
        if (multiState.isolatedMed === name) {
            grp.userData.targetX = 0;
        } else {
            grp.userData.targetX = grp.userData.origX;
        }
    });
    const data = await getCachedTwinData();
    renderMultiMedDetails(data.twins);
};

function ensureMultiThree(twins) {
    const wrap = document.getElementById('multimed-canvas-wrap');
    if (!wrap) return;
    if (multiState.initialized) { startMultiLoop(); return; }
    multiState.initialized = true;

    multiState.scene = new THREE.Scene();
    multiState.scene.background = new THREE.Color(0x0b1322);
    multiState.camera = new THREE.PerspectiveCamera(40, Math.max(1, wrap.clientWidth) / 360, 0.05, 100);
    multiState.camera.position.set(0.0, 2.5, 9.6);
    multiState.renderer = new THREE.WebGLRenderer({ antialias: true });
    multiState.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    multiState.renderer.setSize(wrap.clientWidth || 720, 360);
    wrap.appendChild(multiState.renderer.domElement);
    multiState.controls = new OrbitControls(multiState.camera, multiState.renderer.domElement);
    multiState.controls.enableDamping = true;

    multiState.scene.add(new THREE.AmbientLight(0xffffff, 0.95));
    const dl = new THREE.DirectionalLight(0xfffaf0, 2.2); dl.position.set(4, 8, 6); multiState.scene.add(dl);
    const bl = new THREE.DirectionalLight(0x38bdf8, 1.0); bl.position.set(-5, 4, -5); multiState.scene.add(bl);

    multiState.rootGroup = new THREE.Group();
    multiState.scene.add(multiState.rootGroup);

    // Click in 3D canvas to select & isolate medicine!
    multiState.renderer.domElement.addEventListener('pointerup', (ev) => {
        const rect = multiState.renderer.domElement.getBoundingClientRect();
        multiState.pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
        multiState.pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
        multiState.raycaster.setFromCamera(multiState.pointer, multiState.camera);
        const hits = multiState.raycaster.intersectObjects(multiState.rootGroup.children, true);
        if (hits.length) {
            let cur = hits[0].object;
            while (cur && !cur.userData.medName) cur = cur.parent;
            if (cur && cur.userData.medName) window.isolateMultiMedicine(cur.userData.medName);
        }
    });

    new ResizeObserver(() => {
        if (!multiState.renderer || wrap.offsetParent === null) return;
        multiState.camera.aspect = Math.max(1, wrap.clientWidth) / 360;
        multiState.camera.updateProjectionMatrix();
        multiState.renderer.setSize(wrap.clientWidth, 360);
    }).observe(wrap);

    loadAllFiveModelsInSharedScene(twins);
    startMultiLoop();
}

function loadAllFiveModelsInSharedScene(twins) {
    if (!multiState.rootGroup) return;
    const loadTok = (multiState.loadTok = (multiState.loadTok || 0) + 1);
    while (multiState.rootGroup.children.length) {
        const ch = multiState.rootGroup.children[0];
        multiState.rootGroup.remove(ch);
        if (window.disposeObject3D) window.disposeObject3D(ch);
    }
    multiState.slots = {};

    const loader = multiState._loader || (multiState._loader = new GLTFLoader());
    const xs = [-4.0, -2.0, 0.0, 2.0, 4.0];
    ALL_MEDS.forEach((medName, idx) => {
        const t = twins[medName];
        if (!t) return;
        const grp = new THREE.Group();
        grp.position.set(xs[idx], 0, 0);
        grp.userData.origX = xs[idx];
        grp.userData.targetX = xs[idx];
        grp.userData.medName = medName;
        multiState.rootGroup.add(grp);
        multiState.slots[medName] = grp;

        const url = multiState.mode === 'strip' ? t.models.stripGlb : t.models.tabletGlb;
        const attach = (gltf) => {
            if (loadTok !== multiState.loadTok) {
                if (window.disposeObject3D && gltf && gltf.scene) window.disposeObject3D(gltf.scene);
                return;
            }
            const root = gltf.scene;
            const box = new THREE.Box3().setFromObject(root);
            const sz = new THREE.Vector3(), ctr = new THREE.Vector3();
            box.getSize(sz); box.getCenter(ctr);
            const targetSpan = multiState.mode === 'strip' ? 1.55 : 1.15;
            const sc = targetSpan / Math.max(sz.x, sz.y, sz.z, 0.001);
            root.scale.setScalar(sc);
            root.position.sub(ctr.multiplyScalar(sc));
            grp.add(root);
        };
        if (window.sharedLoadGlb) {
            window.sharedLoadGlb(url, loader, attach);
        } else {
            loader.load(resolveUrl(url), attach);
        }
    });
}

function startMultiLoop() {
    if (multiState.rafId) return;
    function tick() {
        const view = document.getElementById('multi-med-lab-view');
        const gal = document.getElementById('gallery-section');
        if (!view || view.classList.contains('hidden') || !gal || gal.classList.contains('hidden')) {
            multiState.rafId = 0;
            return;
        }
        multiState.rafId = requestAnimationFrame(tick);
        Object.values(multiState.slots).forEach(grp => {
            grp.rotation.y += 0.007;
            if (grp.userData.targetX !== undefined) {
                grp.position.x += (grp.userData.targetX - grp.position.x) * 0.14;
            }
        });
        if (multiState.controls) multiState.controls.update();
        if (multiState.renderer) multiState.renderer.render(multiState.scene, multiState.camera);
    }
    multiState.rafId = requestAnimationFrame(tick);
}

function renderMultiMedDetails(twins) {
    const host = document.getElementById('multimed-comparison-grid');
    if (!host) return;
    const focusList = multiState.isolatedMed === 'ALL' ? ALL_MEDS : [multiState.isolatedMed];
    host.innerHTML = focusList.map(m => {
        const t = twins[m];
        if (!t) return '';
        const tg = t.twinGeometry;
        const safe = esc(m).replace(/'/g, "\\'");
        return `
            <div class="adme-box" style="border-top:3px solid ${MED_COLORS[m] || '#38bdf8'};">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;">
                    <strong style="font-size:0.86rem;">${esc(m)}</strong>
                    <button type="button" class="btn-mini" onclick="window.isolateMultiMedicine('${safe}')">🔍 Isolate</button>
                </div>
                <div><strong>Packaging:</strong> ${esc(tg.tabsPerStrip)} tabs · ${esc(tg.stripLayout)}</div>
                <div><strong>Formulation:</strong> ${esc(t.dosageForm)}</div>
                <div><strong>Ingredients:</strong> ${(t.activeMolecules || []).map(a => `${esc(a.shortLabel)} (${esc(a.formula)})`).join(', ')}</div>
                <div style="margin-top:4px;color:var(--text-muted);font-size:0.71rem;">${esc(t.safety.absorptionSummary)}</div>
            </div>
        `;
    }).join('');
}

// ============================================================================
// 6. 11-STAGE LIFECYCLE TIMELINE & 7. GROUNDED AI RESEARCH ASSISTANT (RESEARCH CENTRE)
// ============================================================================
const LIFECYCLE_STAGES = [
    { id: 'raw',           num: 1,  title: 'Raw Materials',    actLabel: 'Mix Ingredients in Virtual Lab', act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('virtuallab'); window.focusVirtualLabStation?.('mixing'); } },
    { id: 'manufacturing', num: 2,  title: 'Manufacturing',    actLabel: 'Play 9-Stage Manufacturing 3D',  act: (m) => window.openManufacturingAnimation?.(m) },
    { id: 'formation',     num: 3,  title: 'Tablet Formation', actLabel: 'Run Hardness / Compression Lab', act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('virtuallab'); window.selectQcSimulation?.('hardness'); window.selectVLabSimMed?.(m); } },
    { id: 'coating',       num: 4,  title: 'Coating',          actLabel: 'Inspect Coating Stage in Lab',   act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('virtuallab'); window.selectQcSimulation?.('coating'); window.selectVLabSimMed?.(m); } },
    { id: 'packaging',     num: 5,  title: 'Packaging',        actLabel: 'View 3D Blister Strip Twin',     act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('twin'); window.selectDigitalTwinMedicine?.(m).then(() => window.setDigitalTwinModelMode('strip')); } },
    { id: 'identification',num: 6,  title: 'Identification',   actLabel: 'Open AI Identifier & OCR',       act: ()  => window.switchPageSection('identifier') },
    { id: 'disintegration',num: 7,  title: 'Disintegration',   actLabel: 'Watch Dissolution / Release 3D', act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('gallery'); window.selectGalleryMedicine?.(m, false); window.selectGalleryAnimation?.(m, 'DissolutionRelease'); } },
    { id: 'absorption',    num: 8,  title: 'Absorption',       actLabel: 'Open Intestinal Absorption (8)', act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('gallery'); window.selectGalleryMedicine?.(m, false); window.selectScienceStage?.('digestion'); } },
    { id: 'distribution',  num: 9,  title: 'Distribution',     actLabel: 'Inspect Target & Plasma Step',   act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('gallery'); window.selectGalleryMedicine?.(m, false); window.selectScienceStage?.('how_it_works'); } },
    { id: 'metabolism',    num: 10, title: 'Metabolism',       actLabel: 'Open Hepatic Pathways (9)',      act: (m) => { window.switchPageSection('gallery'); window.switch3DLabSubView('gallery'); window.selectGalleryMedicine?.(m, false); window.selectScienceStage?.('metabolism'); } },
    { id: 'elimination',   num: 11, title: 'Elimination',      actLabel: 'Export Full PDF Summary',        act: (m) => window.downloadScientificPdf?.(m) },
];

const lcState = { med: 'Acemiz', stageId: 'raw' };

window.loadLifecycleTimeline = async function (medName) {
    if (ALL_MEDS.includes(medName)) lcState.med = medName;
    const data = await getCachedTwinData();
    const t = data.twins[lcState.med];
    renderLifecycleUI(t);
};

window.selectLifecycleStage = async function (stageId) {
    lcState.stageId = stageId;
    const data = await getCachedTwinData();
    renderLifecycleUI(data.twins[lcState.med]);
};

window.triggerLifecycleAction = function (stageId) {
    const st = LIFECYCLE_STAGES.find(x => x.id === stageId);
    if (st && st.act) st.act(lcState.med);
};

function renderLifecycleUI(t) {
    const pills = document.getElementById('lc-med-pills');
    const host = document.getElementById('res-lifecycle-body');
    if (pills) {
        pills.innerHTML = ALL_MEDS.map(m =>
            `<button type="button" class="med-pill-btn ${m === lcState.med ? 'active' : ''}" onclick="window.loadLifecycleTimeline('${esc(m).replace(/'/g, "\\'")}')">${esc(m)}</button>`
        ).join('');
    }
    if (!host || !t) return;

    const moa = t.mechanismOfAction || {};
    const elim = (t.metabolismElimination || {}).elimination || {};
    const ds = t.digestionStages || [];
    const explainMap = {
        raw:           `Weighed active constituents (${(t.activeMolecules || []).map(a => a.name).join(', ')}) paired with verified formulation matrix.`,
        manufacturing: `Process tailored for ${t.dosageForm}: blending -> granulation -> compression -> ${t.medicine === 'Meftal 250 DT' || t.medicine === 'Montair' ? 'de-dusting (uncoated)' : 'film/sugar glaze coating'}.`,
        formation:     `Compressed into ${t.twinGeometry.shape} core silhouette inside rotary die station.`,
        coating:       `Surface finish: ${t.tabletAppearance}. Protects hygroscopic/light-sensitive actives or omitted in rapid-dispersible/bilayer uncoated tablets.`,
        packaging:     `Sealed inside ${t.twinGeometry.tabsPerStrip}-tablet ${t.twinGeometry.stripLayout} barrier pack with batch and regulatory printing.`,
        identification:`Visual SVM (8,100 HOG + 48 RGB) + CIE Lab Colour + Segmentation + Tesseract Packaging OCR verification aid.`,
        disintegration: t.disintegrationBehavior || 'Tablet core hydrates and disperses prior to intestinal uptake.',
        absorption:    (ds[2] && ds[2].summary) || t.safety.absorptionSummary,
        distribution:  (ds[3] && ds[3].summary) || moa.biologicalEffect,
        metabolism:    ((t.metabolismElimination || {}).liverPathways || []).join(' '),
        elimination:   `Renal: ${elim.renalPct || 'N/A'} · Fecal/Bile: ${elim.fecalPct || 'N/A'} · Half-life: ${elim.halfLife || 'N/A'}.`,
    };

    const sel = LIFECYCLE_STAGES.find(s => s.id === lcState.stageId) || LIFECYCLE_STAGES[0];
    host.innerHTML = `
        <div class="kg-chain-scroll">
            <div class="kg-nodes-row" style="min-width:1180px;">
                ${LIFECYCLE_STAGES.map((st, idx) => `
                    ${idx > 0 ? '<span class="kg-arrow">→</span>' : ''}
                    <button type="button" class="kg-node-btn ${st.id === sel.id ? 'active' : ''}" onclick="window.selectLifecycleStage('${st.id}')">
                        <div style="font-size:0.63rem;color:#38bdf8;font-weight:700;">STAGE ${st.num}</div>
                        <div style="font-size:0.73rem;font-weight:700;margin-top:2px;">${esc(st.title)}</div>
                    </button>
                `).join('')}
            </div>
        </div>
        <div class="card" style="padding:16px;margin-top:14px;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
                <div>
                    <span class="q-chip">Stage ${sel.num} of 11 · ${esc(t.medicine)}</span>
                    <h3 style="margin:6px 0 3px;color:var(--navy);">${esc(sel.title)}</h3>
                </div>
                <button type="button" class="btn-mini primary" onclick="window.triggerLifecycleAction('${sel.id}')">🚀 ${esc(sel.actLabel)}</button>
            </div>
            <p style="font-size:0.82rem;line-height:1.58;margin-top:6px;">${esc(explainMap[sel.id])}</p>
        </div>
    `;
}

window.askContextual3DAssistant = async function (presetQ) {
    const inp = document.getElementById('ctx-ai-input');
    const out = document.getElementById('ctx-ai-reply');
    const q = String(presetQ || (inp ? inp.value : '') || '').trim();
    if (!q || !out) return;
    if (!presetQ && inp) inp.value = '';
    const curMed = document.getElementById('sci-hub-med-title')?.textContent?.split('—')[0]?.trim()
        || window._currentMedicineName || 'Acemiz';
    const curStage = document.querySelector('#science-9-tabs .sci-tab-btn.active')?.getAttribute('data-stage') || 'overview';
    out.innerHTML = `<span style="color:#94a3b8;">⏳ Asking verified assistant for <strong>${esc(curMed)}</strong> (${esc(curStage)})…</span>`;
    try {
        const res = await fetch(resolveUrl('/api/assistant/ask'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: q, medicine: curMed, stage: curStage }),
        });
        const d = await res.json();
        const refs = (d.references || []).slice(0, 3).map(r => `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;">${esc(r.label)}</a>`).join(' · ');
        out.innerHTML = `<div style="padding:8px 10px;border-radius:8px;background:rgba(15,23,42,0.88);border-left:3px solid ${d.verified ? '#10b981' : '#f59e0b'};color:#e2e8f0;font-size:0.76rem;line-height:1.48;">` +
            `<strong>🤖 ${esc(curMed)} (${esc(curStage)}):</strong> ${esc(d.answer)}` +
            (refs ? `<div style="margin-top:4px;font-size:0.69rem;">Sources: ${refs}</div>` : '') +
            `</div>`;
    } catch (err) {
        out.innerHTML = `<span style="color:#fca5a5;">Assistant error: ${esc(err.message)}</span>`;
    }
};

// Grounded AI Research Assistant
const astMessages = [];
window.askResearchAssistant = async function (presetQ) {
    const inp = document.getElementById('ast-question-input');
    const q = String(presetQ || (inp ? inp.value : '') || '').trim();
    const med = document.getElementById('ast-med-context')?.value || '';
    if (!q) return;
    if (!presetQ && inp) inp.value = '';

    const feed = document.getElementById('ast-chat-feed');
    if (feed) feed.insertAdjacentHTML('beforeend', `<div class="sim-match-row" style="justify-content:flex-end;background:rgba(2,132,199,0.10);"><strong>You:</strong>&nbsp;${esc(q)}</div>`);

    try {
        const res = await fetch(resolveUrl('/api/assistant/ask'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: q, medicine: med }),
        });
        const d = await res.json();
        astMessages.push(d);
        const factsHtml = (d.facts || []).length
            ? '<ul style="margin:5px 0 5px 18px;font-size:0.74rem;">' + d.facts.map(f => `<li>${esc(f)}</li>`).join('') + '</ul>'
            : '';
        const refsHtml = (d.references || []).length
            ? '<div style="font-size:0.71rem;margin-top:4px;"><strong>References:</strong> ' +
              d.references.map(r => `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.label)}</a>`).join(' · ') + '</div>'
            : '';
        if (feed) {
            feed.insertAdjacentHTML('beforeend', `
                <div class="adme-box" style="margin-bottom:8px;border-left:4px solid ${d.verified ? '#10b981' : '#f59e0b'};">
                    <div><strong>🤖 Research Assistant ${d.verified ? '(Verified Sources)' : '(Scope / Verification Guard)'}:</strong></div>
                    <div style="margin-top:4px;line-height:1.52;">${esc(d.answer)}</div>
                    ${factsHtml}
                    ${refsHtml}
                    <div style="font-size:0.68rem;color:var(--text-muted);margin-top:4px;">ℹ️ ${esc(d.disclaimer)}</div>
                </div>
            `);
            feed.scrollTop = feed.scrollHeight;
        }
    } catch (err) {
        if (feed) feed.insertAdjacentHTML('beforeend', `<div class="rejection-alert-box">Assistant error: ${esc(err.message)}</div>`);
    }
};

// ============================================================================
// 8. ADVANCED SIMULATION CONTROLS: REVERSE PLAYBACK, SCREENSHOT & VIDEO RECORDING
// ============================================================================
let recObj = null;
let recChunks = [];

window.advToggleReversePlayback = function () {
    const rev = !window._galReversePlay;
    const rate = Number(document.getElementById('adv-speed-select')?.value || 1.0);
    if (window._galApi) window._galApi.setReverse(rev, rate);
    document.getElementById('adv-btn-reverse')?.classList.toggle('active', rev);
};

window.advCaptureScreenshot = function () {
    const pngUrl = window._galApi && window._galApi.captureScreenshotPng();
    if (!pngUrl) {
        alert('Open a 3D Animation in the Gallery first to capture a screenshot.');
        return;
    }
    const med = (window._currentMedicineName || 'medicine').toLowerCase().replace(/\s+/g, '_');
    const a = document.createElement('a');
    a.href = pngUrl;
    a.download = `${med}_3d_capture_${Date.now()}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
};

window.advToggleVideoRecording = function () {
    const btn = document.getElementById('adv-btn-record');
    if (recObj && recObj.state === 'recording') {
        recObj.stop();
        if (btn) { btn.classList.remove('active'); btn.textContent = '⏺ Record Video'; }
        return;
    }
    const canvas = window._galApi && window._galApi.getRenderCanvas();
    if (!canvas || typeof canvas.captureStream !== 'function' || typeof MediaRecorder === 'undefined') {
        alert('WebM video recording is not supported in this browser.');
        return;
    }
    try {
        const stream = canvas.captureStream(30);
        const mime = MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm';
        recChunks = [];
        recObj = new MediaRecorder(stream, { mimeType: mime });
        recObj.ondataavailable = e => { if (e.data && e.data.size > 0) recChunks.push(e.data); };
        recObj.onstop = () => {
            const blob = new Blob(recChunks, { type: 'video/webm' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${(window._currentMedicineName || 'medicine').toLowerCase().replace(/\s+/g, '_')}_3d_recording.webm`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 4000);
        };
        recObj.start();
        if (btn) { btn.classList.add('active'); btn.textContent = '⏹ Stop Recording'; }
    } catch (err) {
        alert('Could not start video recording: ' + (err.message || err));
    }
};

// ============================================================================
// 9. EXTEND RESEARCH CENTRE SWITCHER & AUTOMATED PRESENTATION PROGRESS SYNC
// ============================================================================
const origResSwitch = window.switchResearchSubTabExtended;
window.switchResearchSubTabExtended = function (tab) {
    const valid = ['dashboard', 'compare', 'interactions', 'graph', 'lifecycle', 'assistant'];
    const t = valid.includes(tab) ? tab : 'dashboard';
    ['dashboard', 'compare', 'interactions', 'graph', 'lifecycle', 'assistant'].forEach(k => {
        document.getElementById(`subtab-${k}`)?.classList.toggle('active', k === t);
    });
    document.getElementById('res-lifecycle-view')?.classList.toggle('hidden', t !== 'lifecycle');
    document.getElementById('res-assistant-view')?.classList.toggle('hidden', t !== 'assistant');

    if (t === 'lifecycle' || t === 'assistant') {
        document.getElementById('res-dashboard-view')?.classList.add('hidden');
        document.getElementById('res-compare-view')?.classList.add('hidden');
        document.getElementById('res-interactions-view')?.classList.add('hidden');
        document.getElementById('res-graph-view')?.classList.add('hidden');
        if (t === 'lifecycle') window.loadLifecycleTimeline(window._currentMedicineName || 'Acemiz');
        return;
    }
    if (typeof origResSwitch === 'function') origResSwitch(t);
};

// Keep presentation progress bar synchronized whenever #pres-step-label updates
const presObsTarget = document.getElementById('pres-step-label');
if (presObsTarget) {
    new MutationObserver(() => {
        const txt = presObsTarget.textContent || '';
        const m = txt.match(/Stage\s+(\d+)\/(\d+)/i);
        const bar = document.getElementById('pres-progress-fill');
        if (bar) {
            if (m) bar.style.width = `${Math.round((Number(m[1]) / Number(m[2])) * 100)}%`;
            else if (txt.includes('Completed')) bar.style.width = '100%';
        }
    }).observe(presObsTarget, { childList: true, characterData: true, subtree: true });
}

// Wrap openPlatformSection cleanly so leaving 'gallery' pauses all sub-viewers & returns cleanly
const prevNav = window.switchPageSection || window.openPlatformSection;
if (typeof prevNav === 'function') {
    window.switchPageSection = window.openPlatformSection = function (section) {
        prevNav(section);
        if (section === 'gallery') {
            window.switch3DLabSubView('gallery');
        }
    };
}
