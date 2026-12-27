/* ============================================================================
   NEXT-LEVEL PHARMACEUTICAL INTELLIGENCE MODULES
     - Pharmaceutical Quality Intelligence (Shape, Color Delta-E, Blister Cavities)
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
        const uploadFile = typeof window.prepareUploadImageForApi === 'function'
            ? await window.prepareUploadImageForApi(file)
            : file;
        const makeInit = () => {
            const fd = new FormData();
            fd.append('image', uploadFile);
            return { method: 'POST', body: fd, signal: qiState.ctrl.signal };
        };
        const res = typeof window.fetchWithRetry502 === 'function'
            ? await window.fetchWithRetry502('/api/cv/quality-intelligence', makeInit)
            : await fetch(resolveUrl('/api/cv/quality-intelligence'), makeInit());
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
    const valid = ['gallery', 'virtuallab', 'multimed'];
    const s = valid.includes(sub) ? sub : 'gallery';

    document.querySelectorAll('#lab3d-subnav .res-subtab').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-lab3d') === s);
    });

    // Toggle subviews inside #gallery-section
    const galEls = ['gallery-cards-grid', 'nine-stage-science-hub', 'gallery-stage-panel', 'atomic-explorer-panel'];
    galEls.forEach(id => document.getElementById(id)?.classList.toggle('hidden', s !== 'gallery'));

    document.getElementById('virtual-lab-card')?.classList.toggle('hidden', s !== 'virtuallab');
    document.getElementById('multi-med-lab-view')?.classList.toggle('hidden', s !== 'multimed');

    // Only keep gallery loops ticking when s === 'gallery'
    if (window.setGalleryActive) window.setGalleryActive(s === 'gallery');

    if (s === 'virtuallab') {
        if (window.initVirtualPharmLab) window.initVirtualPharmLab();
    }
    if (s === 'multimed') initMultiMedicineLab();
};

// ============================================================================
// 3. MULTI-MEDICINE SHARED 3D LABORATORY (ALL 5 MEDICINES SIDE BY SIDE)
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
    { id: 'formation',     num: 3,  title: 'Tablet Formation', actLabel: 'Inspect Compression Press in Lab', act: ()  => { window.switchPageSection('gallery'); window.switch3DLabSubView('virtuallab'); window.focusVirtualLabStation?.('compression'); } },
    { id: 'coating',       num: 4,  title: 'Coating',          actLabel: 'Inspect Coating Drum in Lab',     act: ()  => { window.switchPageSection('gallery'); window.switch3DLabSubView('virtuallab'); window.focusVirtualLabStation?.('coating'); } },
    { id: 'packaging',     num: 5,  title: 'Packaging',        actLabel: 'Compare 3D Blister Strips',       act: ()  => { window.switchPageSection('gallery'); window.switch3DLabSubView('multimed'); window.setMultiMedMode?.('strip'); } },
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
    const pendingId = 'ast-wait-' + Date.now();
    if (feed) {
        feed.insertAdjacentHTML('beforeend', `<div class="sim-match-row" style="justify-content:flex-end;background:rgba(2,132,199,0.10);"><strong>You:</strong>&nbsp;${esc(q)}</div>`);
        feed.insertAdjacentHTML('beforeend', `<div id="${pendingId}" style="font-size:0.77rem;color:var(--text-muted);padding:6px 4px;">⏳ Thinking &amp; retrieving scientific answer…</div>`);
        feed.scrollTop = feed.scrollHeight;
    }

    try {
        const res = await fetch(resolveUrl('/api/assistant/ask'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: q, medicine: med }),
        });
        const d = await res.json();
        document.getElementById(pendingId)?.remove();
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
                    <div><strong>🤖 AI Assistant ${d.verified ? '(Verified / Knowledge Base)' : '(General Guidance)'}:</strong></div>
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
