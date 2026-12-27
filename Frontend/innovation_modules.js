/* ============================================================================
   INNOVATION MODULES:
     1. Advanced Computer Vision Workbench (Similarity, Segmentation, Defects, Multi-Image, OCR)
     2. Interactive 3D Virtual Pharmaceutical Laboratory (6 Equipment Stations)
     3. Advanced 3D Visualization Controls & Chemical Bond / Pharmacophore Explorer
     4. Verified Drug Interaction Explorer & Pairwise Checker
     5. Interactive 9-Node Scientific Knowledge Graph
     6. Voice Command Assistant & Automatic Guided Presentation Orchestrator
   ============================================================================ */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader }    from 'three/addons/loaders/GLTFLoader.js';

const ALL_MEDS = ['Acemiz', 'Meftal 250 DT', 'Melecobalamine', 'Montair', 'Zincovit'];
const CACHE_MAP = { interactions: new Map(), pairInt: new Map(), kg: new Map() };

function resolveUrl(p) {
    return typeof window.galResolveUrl === 'function' ? window.galResolveUrl(p) : p;
}

function esc(s) {
    return String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

async function fetchJsonCached(path, bucket) {
    const key = resolveUrl(path);
    if (bucket && bucket.has(key)) return bucket.get(key);
    const fn = window.cachedJsonFetch || (async u => {
        const r = await fetch(u);
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
    });
    const d = await fn(path);
    if (bucket) bucket.set(key, d);
    return d;
}

// ============================================================================
// 1. ADVANCED COMPUTER VISION WORKBENCH (Similarity, Segmentation, Defects, OCR, Multi-Image)
// ============================================================================
const cvState = {
    tab: 'similarity', // 'similarity' | 'segmentation' | 'defects' | 'ocr' | 'multi'
    lastAnalysis: null,
    ocrResult: null,
    ocrRunning: false,
    multiResult: null,
    ctrl: null,
    lastSig: '',
};

window.runCvWorkbenchAnalysis = async function (file) {
    const card = document.getElementById('cv-workbench-card');
    if (!card || !file) return;
    card.style.display = 'block';
    const sig = `${file.name}:${file.size}:${file.lastModified}`;
    if (sig === cvState.lastSig && cvState.lastAnalysis) {
        renderCvWorkbench();
        return;
    }
    if (cvState.ctrl) cvState.ctrl.abort();
    cvState.ctrl = new AbortController();
    cvState.lastSig = sig;
    const body = document.getElementById('cv-workbench-body');
    if (body) body.innerHTML = '<div style="font-size:0.78rem;color:var(--text-muted);">⏳ Running HOG/RGB visual similarity, Otsu segmentation, surface defect scan & OCR preprocessing…</div>';
    try {
        const uploadFile = typeof window.prepareUploadImageForApi === 'function'
            ? await window.prepareUploadImageForApi(file)
            : file;
        const makeInit = () => {
            const fd = new FormData();
            fd.append('image', uploadFile);
            return { method: 'POST', body: fd, signal: cvState.ctrl.signal };
        };
        const res = typeof window.fetchWithRetry502 === 'function'
            ? await window.fetchWithRetry502('/api/cv/analyze', makeInit)
            : await fetch(resolveUrl('/api/cv/analyze'), makeInit());
        if (!res.ok) throw new Error('HTTP ' + res.status);
        cvState.lastAnalysis = await res.json();
        cvState.ocrResult = null;
        renderCvWorkbench();
    } catch (err) {
        if (err && err.name === 'AbortError') return;
        if (body) body.innerHTML = `<div class="rejection-alert-box">CV analysis error: ${esc(err.message)}</div>`;
    }
};

window.switchCvWorkbenchTab = function (tab) {
    cvState.tab = tab;
    renderCvWorkbench();
};

window.runMultiImageIdentification = async function () {
    const inp = document.getElementById('multi-image-input');
    const files = inp && inp.files ? Array.from(inp.files) : [];
    if (!files.length) {
        alert('Select 2 to 6 images of the medicine tablet/strip first.');
        return;
    }
    const statusEl = document.getElementById('cv-multi-status');
    if (statusEl) statusEl.textContent = `⏳ Fusing predictions across ${files.length} uploaded views…`;
    try {
        const prepared = [];
        for (const f of files.slice(0, 6)) {
            prepared.push(typeof window.prepareUploadImageForApi === 'function' ? await window.prepareUploadImageForApi(f) : f);
        }
        const makeInit = () => {
            const fd = new FormData();
            prepared.forEach(pf => fd.append('images', pf));
            return { method: 'POST', body: fd };
        };
        const res = typeof window.fetchWithRetry502 === 'function'
            ? await window.fetchWithRetry502('/api/cv/predict-multi', makeInit)
            : await fetch(resolveUrl('/api/cv/predict-multi'), makeInit());
        if (!res.ok) throw new Error('HTTP ' + res.status);
        cvState.multiResult = await res.json();
        cvState.tab = 'multi';
        renderCvWorkbench();

        const mr = cvState.multiResult;
        if (!mr.rejected && ALL_MEDS.includes(mr.predicted_medicine)) {
            if (window.updateTabletColor) window.updateTabletColor(mr.predicted_medicine);
            if (window.renderSafetyGuide) window.renderSafetyGuide(mr.predicted_medicine);
        }
    } catch (err) {
        if (statusEl) statusEl.textContent = '❌ Multi-image error: ' + err.message;
    }
};

async function ensureTesseractScript() {
    if (window.Tesseract) return window.Tesseract;
    await new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';
        s.onload = resolve;
        s.onerror = () => reject(new Error('Tesseract.js CDN unavailable (offline or blocked).'));
        document.head.appendChild(s);
    });
    return window.Tesseract;
}

window.runPackagingOcrScan = async function () {
    if (!cvState.lastAnalysis || !cvState.lastAnalysis.ocrPreprocess) {
        alert('Upload an image first so the OCR contrast crop can be prepared.');
        return;
    }
    cvState.ocrRunning = true;
    cvState.tab = 'ocr';
    renderCvWorkbench();
    try {
        const Tesseract = await ensureTesseractScript();
        const ocrImg = cvState.lastAnalysis.ocrPreprocess.ocrEnhancedDataUrl;
        const worker = await Tesseract.createWorker('eng');
        const ret = await worker.recognize(ocrImg);
        await worker.terminate();
        const rawText = (ret && ret.data && ret.data.text) || '';
        const matchRes = await fetch(resolveUrl('/api/cv/ocr-match'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: rawText }),
        });
        cvState.ocrResult = await matchRes.json();
    } catch (err) {
        cvState.ocrResult = { error: err.message || String(err), matched: false, rawText: '' };
    } finally {
        cvState.ocrRunning = false;
        renderCvWorkbench();
    }
};

function renderCvWorkbench() {
    const card = document.getElementById('cv-workbench-card');
    const body = document.getElementById('cv-workbench-body');
    if (!card || !body) return;
    card.style.display = 'block';

    document.querySelectorAll('#cv-tabs-row .cv-tab-btn').forEach(b => {
        b.classList.toggle('active', b.getAttribute('data-cvtab') === cvState.tab);
    });

    const a = cvState.lastAnalysis;
    if (cvState.tab === 'multi') {
        const mr = cvState.multiResult;
        const rowsHtml = mr ? (mr.perImageResults || []).map(r => `
            <tr>
                <td>${esc(r.filename)}</td>
                <td><strong>${esc(r.predicted)}</strong></td>
                <td>${esc(r.topScore)}</td>
                <td>${esc(r.qualityStatus)} (${esc(r.sharpnessScore)})</td>
                <td>${esc(r.weightUsed)}</td>
            </tr>
        `).join('') : '';
        body.innerHTML = `
            <div style="font-size:0.78rem;margin-bottom:8px;">
                Upload <strong>2 to 6 angles</strong> (e.g., front blister, foil back, individual tablet) for sharpness-weighted LinearSVC fusion:
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px;">
                <input type="file" id="multi-image-input" accept="image/*" multiple style="font-size:0.75rem;" />
                <button type="button" class="btn-mini primary" onclick="window.runMultiImageIdentification()">🚀 Identify Multi-View</button>
            </div>
            <div id="cv-multi-status" style="font-size:0.74rem;color:var(--text-muted);margin-bottom:6px;"></div>
            ${mr ? `
                <div style="padding:10px;border-radius:8px;border:1px solid #0284c7;background:rgba(2,132,199,0.09);font-size:0.79rem;margin-bottom:8px;">
                    <strong>Fused Consensus (${esc(mr.imageCount)} views):</strong>
                    <span style="font-size:0.92rem;font-weight:700;color:${mr.rejected ? '#ef4444' : '#0284c7'};"> ${esc(mr.predicted_medicine)}</span>
                    <div style="font-size:0.73rem;margin-top:3px;">Top-3 Fused Margins: ${(mr.top_predictions || []).map(x => `${esc(x.medicine)} (${esc(x.decisionScore)})`).join(' · ')}</div>
                    <div style="font-size:0.69rem;color:var(--text-muted);margin-top:3px;">${esc(mr.fusionNote)}</div>
                </div>
                <div style="overflow-x:auto;">
                    <table class="sg-comp-table" style="font-size:0.72rem;">
                        <thead><tr><th>File</th><th>Pred</th><th>Score</th><th>Quality</th><th>Weight</th></tr></thead>
                        <tbody>${rowsHtml}</tbody>
                    </table>
                </div>
            ` : ''}
        `;
        return;
    }

    if (!a) {
        body.innerHTML = '<div style="font-size:0.78rem;color:var(--text-muted);">Upload or capture a medicine photo first to inspect similarity matches, segmentation, surface defects, or packaging OCR.</div>';
        return;
    }

    if (cvState.tab === 'similarity') {
        const matches = (a.similarity && a.similarity.matches) || [];
        body.innerHTML = `
            <div style="font-size:0.73rem;color:var(--text-muted);margin-bottom:8px;">${esc(a.similarity && a.similarity.metricNote)}</div>
            ${matches.map(m => `
                <div class="sim-match-row">
                    <img class="sim-match-thumb" src="${resolveUrl(m.referenceSampleUrl)}" alt="${esc(m.medicine)} ref" />
                    <div style="flex:1;min-width:0;">
                        <div style="display:flex;justify-content:space-between;gap:6px;">
                            <strong>#${m.rank} · ${esc(m.medicine)}</strong>
                            <span>Affinity: <strong>${esc(m.affinityScore)}</strong></span>
                        </div>
                        <div style="font-size:0.70rem;color:var(--text-muted);">
                            HOG Shape cos: <strong>${esc(m.shapeEdgeCosine)}</strong> · RGB Color cos: <strong>${esc(m.colorCosine)}</strong> · Manifold RMS: ${esc(m.rmsDistance)}
                        </div>
                    </div>
                </div>
            `).join('')}
        `;
    } else if (cvState.tab === 'segmentation') {
        const s = a.segmentation || {};
        body.innerHTML = `
            <div class="xai-grid">
                <div class="xai-img-box">
                    <img src="${s.segmentedDataUrl}" alt="Segmented foreground cutout" />
                    <div class="xai-img-caption">Otsu + Morphological Foreground Cutout</div>
                </div>
                <div style="font-size:0.77rem;line-height:1.55;padding:6px;">
                    <div><strong>Foreground Coverage:</strong> ${esc(s.foregroundCoveragePct)}% of frame</div>
                    <div><strong>Region Solidity:</strong> ${esc(s.solidity)}</div>
                    <div><strong>Bounding Box (256px):</strong> [${esc(s.bbox?.x0)}, ${esc(s.bbox?.y0)}] → [${esc(s.bbox?.x1)}, ${esc(s.bbox?.y1)}]</div>
                    <div style="color:var(--text-muted);font-size:0.71rem;margin-top:6px;">Separates the pill or blister pack contour (cyan border) from table background clutter.</div>
                </div>
            </div>
        `;
    } else if (cvState.tab === 'defects') {
        const d = a.defectAnalysis || {};
        body.innerHTML = `
            <div class="xai-grid">
                <div class="xai-img-box">
                    <img src="${d.defectOverlayDataUrl}" alt="Surface defect inspection map" />
                    <div class="xai-img-caption">Red = crack/edge spikes · Amber = color spots</div>
                </div>
                <div style="font-size:0.77rem;line-height:1.55;padding:6px;">
                    <div><strong>Surface Status:</strong> ${esc(d.surfaceStatus)}</div>
                    <div><strong>Irregularity Ratio:</strong> ${esc(d.irregularityPct)}% (Edges: ${esc(d.edgeAnomalyPct)}%, Spots: ${esc(d.spotPixelPct)}%)</div>
                    <div><strong>Color Uniformity:</strong> ${esc(d.colorUniformityPct)}%</div>
                    <div style="color:var(--text-muted);font-size:0.71rem;margin-top:6px;">⚠️ ${esc(d.disclaimer)}</div>
                </div>
            </div>
        `;
    } else if (cvState.tab === 'ocr') {
        const o = a.ocrPreprocess || {};
        const r = cvState.ocrResult;
        body.innerHTML = `
            <div class="xai-grid">
                <div class="xai-img-box">
                    <img src="${o.ocrEnhancedDataUrl}" alt="Contrast-enhanced OCR strip crop" />
                    <div class="xai-img-caption">Contrast-Enhanced Strip ROI for OCR</div>
                </div>
                <div style="font-size:0.77rem;line-height:1.5;padding:4px;">
                    <button type="button" class="btn-mini primary" onclick="window.runPackagingOcrScan()" ${cvState.ocrRunning ? 'disabled' : ''}>
                        ${cvState.ocrRunning ? '⏳ Running Tesseract.js OCR…' : '🔎 Extract Blister Text (OCR)'}
                    </button>
                    ${r ? (r.error
                        ? `<div style="margin-top:8px;color:#ef4444;font-size:0.73rem;">OCR unavailable: ${esc(r.error)}</div>`
                        : `<div style="margin-top:8px;">
                            <div><strong>Recognized Text:</strong></div>
                            <div style="background:rgba(15,23,42,0.08);padding:6px;border-radius:6px;font-family:monospace;font-size:0.70rem;max-height:74px;overflow:auto;">${esc(r.rawText || '(no readable text extracted)')}</div>
                            <div style="margin-top:6px;">${r.matched
                                ? `✅ Matched <strong>${esc(r.topMatch)}</strong> (${(r.candidates[0].matchedStrongTerms || []).concat(r.candidates[0].matchedSupportTerms || []).map(esc).join(', ')})`
                                : 'ℹ️ No verified brand/generic packaging keywords matched in OCR output.'}</div>
                        </div>`) : '<div style="margin-top:8px;color:var(--text-muted);font-size:0.72rem;">Runs client-side Tesseract.js text recognition on the sharpened strip crop and checks brand/API names.</div>'}
                </div>
            </div>
        `;
    }
}

// ============================================================================
// 2. VIRTUAL PHARMACEUTICAL LABORATORY (Interactive 6-Station Three.js Suite)
// ============================================================================
const vlabState = {
    initialized: false,
    loaded: false,
    manifest: null,
    scene: null, camera: null, renderer: null, controls: null, mixer: null,
    camTargetPos: null, ctrlTargetPos: null, lerpActive: false,
    lastMs: 0, rafId: 0, activeStation: 'overview',
};

window.initVirtualPharmLab = async function () {
    const wrap = document.getElementById('vlab-canvas-wrap');
    const stList = document.getElementById('vlab-stations-list');
    if (!wrap || !stList) return;

    if (!vlabState.manifest) {
        try {
            vlabState.manifest = await fetchJsonCached('/api/virtual-lab');
        } catch (err) {
            stList.innerHTML = `<div class="rejection-alert-box">Could not load Virtual Lab: ${esc(err.message)}</div>`;
            return;
        }
    }
    const m = vlabState.manifest;
    const dl = document.getElementById('vlab-btn-download');
    if (dl && m.blendAvailable) {
        dl.href = resolveUrl(m.blendDownloadUrl);
        dl.style.display = 'inline-flex';
    }
    stList.innerHTML = (m.stations || []).map(s => `
        <button type="button" class="vlab-station-btn ${vlabState.activeStation === s.id ? 'active' : ''}"
            onclick="window.focusVirtualLabStation('${esc(s.id)}')">
            <div>${esc(s.name)}</div>
            <div style="font-size:0.69rem;color:var(--text-muted);font-weight:400;margin-top:2px;">${esc(s.role)}</div>
        </button>
    `).join('');

    if (!vlabState.initialized && m.available) {
        vlabState.initialized = true;
        vlabState.scene = new THREE.Scene();
        vlabState.scene.background = new THREE.Color(0x0b1322);
        vlabState.camera = new THREE.PerspectiveCamera(42, Math.max(1, wrap.clientWidth) / Math.max(1, wrap.clientHeight), 0.1, 100);
        vlabState.camera.position.set(0.0, 4.4, 10.5);
        vlabState.renderer = new THREE.WebGLRenderer({ antialias: true });
        vlabState.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        vlabState.renderer.setSize(wrap.clientWidth || 640, wrap.clientHeight || 360);
        wrap.appendChild(vlabState.renderer.domElement);
        vlabState.controls = new OrbitControls(vlabState.camera, vlabState.renderer.domElement);
        vlabState.controls.enableDamping = true;
        vlabState.controls.target.set(0, 0.4, 0);

        vlabState.scene.add(new THREE.AmbientLight(0xffffff, 0.85));
        const key = new THREE.DirectionalLight(0xfffaf0, 2.2);
        key.position.set(5, 8, 6);
        vlabState.scene.add(key);
        const rim = new THREE.DirectionalLight(0x38bdf8, 1.1);
        rim.position.set(-6, 4, -5);
        vlabState.scene.add(rim);

        new GLTFLoader().load(resolveUrl(m.glbUrl), (gltf) => {
            vlabState.scene.add(gltf.scene);
            if (gltf.animations && gltf.animations.length) {
                vlabState.mixer = new THREE.AnimationMixer(gltf.scene);
                vlabState.mixer.clipAction(gltf.animations[0]).play();
            }
            vlabState.loaded = true;
            const loadEl = document.getElementById('vlab-loading');
            if (loadEl) loadEl.style.display = 'none';
        });

        new ResizeObserver(() => {
            if (!vlabState.renderer || wrap.offsetParent === null) return;
            vlabState.camera.aspect = Math.max(1, wrap.clientWidth) / Math.max(1, wrap.clientHeight);
            vlabState.camera.updateProjectionMatrix();
            vlabState.renderer.setSize(wrap.clientWidth, wrap.clientHeight);
        }).observe(wrap);
    }
    startVirtualLabLoop();
};

function startVirtualLabLoop() {
    if (vlabState.rafId) return;
    function tick(ms) {
        const gal = document.getElementById('gallery-section');
        if (!gal || gal.classList.contains('hidden')) {
            vlabState.rafId = 0;
            return;
        }
        vlabState.rafId = requestAnimationFrame(tick);
        const dt = vlabState.lastMs ? Math.min(0.05, (ms - vlabState.lastMs) / 1000) : 0.016;
        vlabState.lastMs = ms;
        if (vlabState.mixer) vlabState.mixer.update(dt);
        if (vlabState.lerpActive && vlabState.camTargetPos && vlabState.ctrlTargetPos) {
            vlabState.camera.position.lerp(vlabState.camTargetPos, 0.12);
            vlabState.controls.target.lerp(vlabState.ctrlTargetPos, 0.12);
            if (vlabState.camera.position.distanceTo(vlabState.camTargetPos) < 0.04) vlabState.lerpActive = false;
        }
        if (vlabState.controls) vlabState.controls.update();
        if (vlabState.renderer && vlabState.scene && vlabState.camera) {
            vlabState.renderer.render(vlabState.scene, vlabState.camera);
        }
    }
    vlabState.rafId = requestAnimationFrame(tick);
}

window.focusVirtualLabStation = function (stationId) {
    vlabState.activeStation = stationId;
    const st = ((vlabState.manifest && vlabState.manifest.stations) || []).find(s => s.id === stationId);
    if (st && vlabState.camera) {
        vlabState.camTargetPos = new THREE.Vector3(...st.cam);
        vlabState.ctrlTargetPos = new THREE.Vector3(...st.target);
        vlabState.lerpActive = true;
    }
    document.querySelectorAll('.vlab-station-btn').forEach(b => {
        b.classList.toggle('active', b.getAttribute('onclick').includes(`'${stationId}'`));
    });
    const hud = document.getElementById('vlab-hud-label');
    if (hud && st) hud.textContent = `🏭 ${st.name}`;
    startVirtualLabLoop();
};

// ============================================================================
// 3. ADVANCED VISUALIZATION CONTROL PANEL + CHEMICAL BOND EXPLORER
// ============================================================================
let advSlowMo = false;
let advTransparent = false;

window.onGalleryModelLoaded = function () {
    const sel = document.getElementById('adv-isolate-select');
    if (sel && window._galApi) {
        const parts = window._galApi.getComponents();
        sel.innerHTML = '<option value="ALL">Isolate: All Components</option>' +
            parts.map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join('');
    }
    const exp = document.getElementById('adv-explode-slider');
    if (exp) exp.value = '0';
    advTransparent = false;
    const tBtn = document.getElementById('adv-btn-transp');
    if (tBtn) tBtn.classList.remove('active');
};

window.advSetAnimationSpeed = function (val) {
    const rate = Number(val) || 1.0;
    advSlowMo = rate < 0.99;
    const btn = document.getElementById('adv-btn-slowmo');
    if (btn) btn.classList.toggle('active', advSlowMo);
    if (window._galApi) window._galApi.setSpeed(rate);
};

window.advToggleSlowMotion = function () {
    advSlowMo = !advSlowMo;
    const rate = advSlowMo ? 0.30 : 1.0;
    const sel = document.getElementById('adv-speed-select');
    if (sel) sel.value = advSlowMo ? '0.25' : '1.0';
    const btn = document.getElementById('adv-btn-slowmo');
    if (btn) btn.classList.toggle('active', advSlowMo);
    if (window._galApi) window._galApi.setSpeed(rate);
};

window.advSetCameraPreset = function (preset) {
    if (window._galApi) window._galApi.setCameraPreset(preset);
};

window.advIsolateComponent = function (name) {
    if (window._galApi) window._galApi.isolateComponent(name);
};

window.advToggleTransparent = function () {
    advTransparent = !advTransparent;
    const btn = document.getElementById('adv-btn-transp');
    if (btn) btn.classList.toggle('active', advTransparent);
    if (window._galApi) window._galApi.setTransparentMode(advTransparent);
};

window.advSetExplodedAmount = function (pct) {
    const lbl = document.getElementById('adv-explode-pct');
    if (lbl) lbl.textContent = `${pct}%`;
    if (window._galApi) window._galApi.setExplodedView(Number(pct) / 100.0);
};

window.advResetVisualization = function () {
    advSlowMo = false;
    advTransparent = false;
    const sel = document.getElementById('adv-speed-select'); if (sel) sel.value = '1.0';
    const iso = document.getElementById('adv-isolate-select'); if (iso) iso.value = 'ALL';
    const exp = document.getElementById('adv-explode-slider'); if (exp) exp.value = '0';
    const lbl = document.getElementById('adv-explode-pct'); if (lbl) lbl.textContent = '0%';
    document.getElementById('adv-btn-slowmo')?.classList.remove('active');
    document.getElementById('adv-btn-transp')?.classList.remove('active');
    if (window._galApi) window._galApi.resetAll();
};

// Interactive Chemical Bond Explorer Hook
let bondCursor = 0;
window.onMolBondsReady = function () {
    const sel = document.getElementById('bond-select-dropdown');
    if (!sel || !window._molApi) return;
    const bonds = window._molApi.getBonds();
    bondCursor = 0;
    sel.innerHTML = `<option value="-1">Select Chemical Bond (${bonds.length} bonds)…</option>` +
        bonds.map(b => `<option value="${b.globalIdx}">#${b.idx + 1} (${b.molName}): ${b.atomALabel} ↔ ${b.atomBLabel} [${b.order >= 2 ? 'Double' : 'Single'}, ${b.lengthAngstrom} Å]</option>`).join('');
};

window.selectChemicalBondFromUI = function (idxVal) {
    const idx = Number(idxVal);
    if (idx >= 0 && window._molApi) {
        bondCursor = idx;
        window._molApi.focusBond(idx);
    }
};

window.stepChemicalBond = function (delta) {
    if (!window._molApi) return;
    const bonds = window._molApi.getBonds();
    if (!bonds.length) return;
    bondCursor = (bondCursor + delta + bonds.length) % bonds.length;
    const sel = document.getElementById('bond-select-dropdown');
    if (sel) sel.value = String(bondCursor);
    window._molApi.focusBond(bondCursor);
};

// ============================================================================
// 4. VERIFIED DRUG INTERACTION EXPLORER & 5. KNOWLEDGE GRAPH (RESEARCH CENTRE)
// ============================================================================
window.loadDrugInteractionExplorer = async function (medName) {
    const target = ALL_MEDS.includes(medName) ? medName : 'Acemiz';
    const host = document.getElementById('res-interactions-body');
    if (!host) return;
    host.innerHTML = '<div style="font-size:0.80rem;color:var(--text-muted);">⏳ Loading verified drug interactions & molecular target data…</div>';
    try {
        const d = await fetchJsonCached(`/api/interactions/${encodeURIComponent(target)}`, CACHE_MAP.interactions);
        host.innerHTML = `
            <div class="cmp-non-interchange" style="background:rgba(245,158,11,0.12);border-color:#f59e0b;color:inherit;">
                ⚠️ <strong>Verified Clinical Reference Scope:</strong> ${esc(d.disclaimer)}
            </div>
            <div class="res-two-col">
                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:8px;"><span>🎯</span> Biological Targets &amp; Molecular Action — ${esc(d.medicine)}</div>
                    <div style="font-size:0.78rem;line-height:1.55;">
                        <div><strong>Targets:</strong></div>
                        <ul style="margin:4px 0 8px 18px;">${(d.biologicalTargets || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul>
                        <div><strong>Molecular Interaction Mechanism:</strong> ${esc(d.molecularInteractionMechanism)}</div>
                        <div style="margin-top:8px;"><strong>Pharmacological Pathway Steps:</strong></div>
                        <ol style="margin:4px 0 0 18px;">${(d.pharmacologicalSteps || []).map(s => `<li>${esc(s)}</li>`).join('')}</ol>
                    </div>
                </div>
                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:8px;"><span>⚖️</span> Check Co-Administration Between Trained Medicines</div>
                    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px;">
                        <select id="int-pair-a" onchange="window.checkPairInteractionsUI()">
                            ${ALL_MEDS.map(m => `<option value="${esc(m)}" ${m === target ? 'selected' : ''}>${esc(m)}</option>`).join('')}
                        </select>
                        <span>+</span>
                        <select id="int-pair-b" onchange="window.checkPairInteractionsUI()">
                            ${ALL_MEDS.map(m => `<option value="${esc(m)}" ${m === (target === 'Acemiz' ? 'Meftal 250 DT' : 'Acemiz') ? 'selected' : ''}>${esc(m)}</option>`).join('')}
                        </select>
                    </div>
                    <div id="int-pair-result" style="font-size:0.78rem;line-height:1.5;"></div>
                </div>
            </div>
            <div class="card" style="padding:16px;">
                <div class="card-title" style="margin-bottom:8px;"><span>⚠️</span> Verified Drug &amp; Food Interactions</div>
                <table class="sg-comp-table">
                    <thead><tr><th style="width:24%;">Interacting Agent</th><th style="width:18%;">Risk Tier</th><th>Mechanism &amp; Precaution</th></tr></thead>
                    <tbody>
                        ${(d.drugAndFoodInteractions || []).map(i => `
                            <tr>
                                <td><strong>${esc(i.substance)}</strong></td>
                                <td><span class="badge-role ${i.severity.includes('High') ? 'role-active' : 'role-coating'}">${esc(i.severity)}</span></td>
                                <td>${esc(i.detail)}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;
        window.checkPairInteractionsUI();
    } catch (err) {
        host.innerHTML = `<div class="rejection-alert-box">Interaction API error: ${esc(err.message)}</div>`;
    }
};

window.checkPairInteractionsUI = async function () {
    const a = document.getElementById('int-pair-a')?.value || 'Acemiz';
    const b = document.getElementById('int-pair-b')?.value || 'Meftal 250 DT';
    const box = document.getElementById('int-pair-result');
    if (!box) return;
    try {
        const res = await fetchJsonCached(`/api/interactions/pair?med_a=${encodeURIComponent(a)}&med_b=${encodeURIComponent(b)}`, CACHE_MAP.pairInt);
        const isHigh = String(res.severity).includes('High') || String(res.severity).includes('Duplicate');
        box.innerHTML = `
            <div style="padding:10px;border-radius:8px;border:1.5px solid ${isHigh ? '#ef4444' : '#f59e0b'};background:${isHigh ? 'rgba(239,68,68,0.10)' : 'rgba(245,158,11,0.10)'};">
                <strong>${esc(res.severity)}</strong>
                <div style="margin-top:4px;">${esc(res.summary)}</div>
            </div>
        `;
    } catch (err) {
        box.textContent = 'Pair check error: ' + err.message;
    }
};

// Interactive Scientific Knowledge Graph
let kgState = { graph: null, selectedId: 'medicine' };

window.loadScientificKnowledgeGraph = async function (medName) {
    const target = ALL_MEDS.includes(medName) ? medName : 'Acemiz';
    const host = document.getElementById('res-graph-body');
    if (!host) return;
    host.innerHTML = '<div style="font-size:0.80rem;color:var(--text-muted);">⏳ Building connected 9-node pharmaceutical knowledge graph…</div>';
    try {
        kgState.graph = await fetchJsonCached(`/api/knowledge-graph/${encodeURIComponent(target)}`, CACHE_MAP.kg);
        kgState.selectedId = 'medicine';
        renderKnowledgeGraphUI();
    } catch (err) {
        host.innerHTML = `<div class="rejection-alert-box">Knowledge Graph error: ${esc(err.message)}</div>`;
    }
};

window.selectKnowledgeGraphNode = function (nodeId) {
    kgState.selectedId = nodeId;
    renderKnowledgeGraphUI();
};

window.triggerKnowledgeGraphAction = function (actionType, arg) {
    const med = (kgState.graph && kgState.graph.medicine) || 'Acemiz';
    if (actionType === 'stage') {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            if (window.selectScienceStage) window.selectScienceStage(arg);
            document.getElementById('nine-stage-science-hub')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 220);
    } else if (actionType === 'molecule') {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            document.getElementById('atomic-explorer-panel')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 250);
    } else if (actionType === 'interactions') {
        window.switchResearchSubTabExtended('interactions');
    } else if (actionType === 'dissolution') {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            if (window.selectGalleryAnimation) window.selectGalleryAnimation(med, 'DissolutionRelease');
            document.getElementById('gallery-viewer-shell')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 250);
    } else if (actionType === 'pdf') {
        if (window.downloadScientificPdf) window.downloadScientificPdf(med);
    }
};

function renderKnowledgeGraphUI() {
    const host = document.getElementById('res-graph-body');
    const g = kgState.graph;
    if (!host || !g) return;
    const sel = (g.nodes || []).find(n => n.id === kgState.selectedId) || g.nodes[0];

    const chainHtml = (g.nodes || []).map((n, idx) => `
        ${idx > 0 ? '<span class="kg-arrow">→</span>' : ''}
        <button type="button" class="kg-node-btn ${n.id === sel.id ? 'active' : ''}" onclick="window.selectKnowledgeGraphNode('${esc(n.id)}')">
            <div style="font-size:0.64rem;color:#38bdf8;font-weight:700;text-transform:uppercase;">${idx + 1}. ${esc(n.label)}</div>
            <div style="font-size:0.74rem;font-weight:700;margin-top:3px;line-height:1.25;">${esc(String(n.value).slice(0, 34))}</div>
            <div style="font-size:0.63rem;color:#94a3b8;margin-top:2px;">${esc(String(n.sub).slice(0, 28))}</div>
        </button>
    `).join('');

    host.innerHTML = `
        <div class="kg-chain-scroll">
            <div class="kg-nodes-row">${chainHtml}</div>
        </div>
        <div class="card" style="padding:16px;margin-top:14px;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
                <div>
                    <span class="q-chip">Node ${esc(sel.order)} of 9 · ${esc(sel.label)}</span>
                    <h3 style="margin:6px 0 4px;font-size:1.04rem;color:var(--navy);">${esc(sel.value)}</h3>
                </div>
                <button type="button" class="btn-mini primary" onclick="window.triggerKnowledgeGraphAction('${esc(sel.actionType)}', '${esc(sel.actionArg).replace(/'/g, "\\'")}')">
                    🚀 ${esc(sel.actionLabel)}
                </button>
            </div>
            <p style="font-size:0.82rem;line-height:1.58;margin-top:4px;">${esc(sel.detail)}</p>
        </div>
    `;
}

// Cleanly extend Research Centre tabs to cover Dashboard | Comparison | Drug Interactions | Knowledge Graph
window.switchResearchSubTabExtended = function (tab) {
    const valid = ['dashboard', 'compare', 'interactions', 'graph'];
    const t = valid.includes(tab) ? tab : 'dashboard';
    document.getElementById('subtab-dashboard')?.classList.toggle('active', t === 'dashboard');
    document.getElementById('subtab-compare')?.classList.toggle('active', t === 'compare');
    document.getElementById('subtab-interactions')?.classList.toggle('active', t === 'interactions');
    document.getElementById('subtab-graph')?.classList.toggle('active', t === 'graph');

    document.getElementById('res-dashboard-view')?.classList.toggle('hidden', t !== 'dashboard');
    document.getElementById('res-compare-view')?.classList.toggle('hidden', t !== 'compare');
    document.getElementById('res-interactions-view')?.classList.toggle('hidden', t !== 'interactions');
    document.getElementById('res-graph-view')?.classList.toggle('hidden', t !== 'graph');

    const activeMed = document.getElementById('res-med-pills')?.querySelector('.active')?.textContent.trim()
        || window._currentMedicineName || 'Acemiz';
    const curMed = ALL_MEDS.includes(activeMed) ? activeMed : 'Acemiz';

    if (t === 'dashboard' || t === 'compare') {
        if (typeof window.switchResearchSubTab === 'function') window.switchResearchSubTab(t);
    } else if (t === 'interactions') {
        window.loadDrugInteractionExplorer(curMed);
    } else if (t === 'graph') {
        window.loadScientificKnowledgeGraph(curMed);
    }
};

// ============================================================================
// 5. INTERACTIVE VOICE COMMAND ASSISTANT & 6. GUIDED PRESENTATION MODE
// ============================================================================
let speechRec = null;

window.startVoiceCommandListening = function () {
    const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const statusEl = document.getElementById('voice-cmd-feedback');
    if (!Rec) {
        if (statusEl) statusEl.textContent = 'ℹ️ SpeechRecognition unsupported in this browser — type or click any command chip below.';
        return;
    }
    try {
        speechRec = new Rec();
        speechRec.lang = 'en-US';
        speechRec.interimResults = false;
        if (statusEl) statusEl.textContent = '🎙️ Listening for command…';
        speechRec.onresult = (ev) => {
            const transcript = ev.results[0][0].transcript;
            const inp = document.getElementById('voice-cmd-input');
            if (inp) inp.value = transcript;
            window.executeVoiceCommand(transcript);
        };
        speechRec.onerror = (ev) => {
            if (statusEl) statusEl.textContent = 'ℹ️ Mic error (' + ev.error + ') — use text/chip commands.';
        };
        speechRec.start();
    } catch (err) {
        if (statusEl) statusEl.textContent = 'ℹ️ Mic unavailable: ' + err.message;
    }
};

window.executeVoiceCommand = function (rawText) {
    const cmd = String(rawText || document.getElementById('voice-cmd-input')?.value || '').trim().toLowerCase();
    const statusEl = document.getElementById('voice-cmd-feedback');
    if (!cmd) return;

    const med = (ALL_MEDS.find(m => cmd.includes(m.toLowerCase()))) || window._currentMedicineName || 'Acemiz';

    const routeStage = async (stageKey, scrollId) => {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            if (window.selectScienceStage) window.selectScienceStage(stageKey);
            document.getElementById(scrollId || 'nine-stage-science-hub')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 240);
    };

    if (cmd.includes('composition') || cmd.includes('ingredient')) {
        routeStage('composition');
        if (statusEl) statusEl.textContent = `✅ Executed: Explain Composition (${med})`;
    } else if (cmd.includes('atom')) {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            if (window.selectScienceStage) window.selectScienceStage('atom');
            if (window.molExplorerControl) window.molExplorerControl('diveSelectedAtom');
            document.getElementById('atomic-explorer-panel')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 300);
        if (statusEl) statusEl.textContent = `✅ Executed: Show Atomic Structure (${med})`;
    } else if (cmd.includes('molecule') || cmd.includes('molecular') || cmd.includes('bond')) {
        routeStage('molecule', 'atomic-explorer-panel');
        if (statusEl) statusEl.textContent = `✅ Executed: Open Molecular Visualization (${med})`;
    } else if (cmd.includes('digestion') || cmd.includes('absorption')) {
        routeStage('digestion');
        if (statusEl) statusEl.textContent = `✅ Executed: Explain Digestion & Absorption (${med})`;
    } else if (cmd.includes('mechanism') || cmd.includes('how it works') || cmd.includes('action')) {
        routeStage('how_it_works');
        if (statusEl) statusEl.textContent = `✅ Executed: Explain Mechanism of Action (${med})`;
    } else if (cmd.includes('metabolism') || cmd.includes('elimination')) {
        routeStage('metabolism');
        if (statusEl) statusEl.textContent = `✅ Executed: Explain Metabolism & Elimination (${med})`;
    } else if (cmd.includes('compar')) {
        if (window.openCompareWithMedicine) window.openCompareWithMedicine(med);
        if (statusEl) statusEl.textContent = `✅ Executed: Open Medicine Comparison`;
    } else if (cmd.includes('interaction')) {
        window.switchPageSection('research');
        setTimeout(() => window.switchResearchSubTabExtended('interactions'), 150);
        if (statusEl) statusEl.textContent = `✅ Executed: Open Drug Interaction Explorer`;
    } else if (cmd.includes('knowledge') || cmd.includes('graph')) {
        window.switchPageSection('research');
        setTimeout(() => window.switchResearchSubTabExtended('graph'), 150);
        if (statusEl) statusEl.textContent = `✅ Executed: Open Scientific Knowledge Graph`;
    } else if (cmd.includes('manufactur')) {
        if (window.openManufacturingAnimation) window.openManufacturingAnimation(med);
        if (statusEl) statusEl.textContent = `✅ Executed: Manufacturing Simulation (${med})`;
    } else if (cmd.includes('dissolution') || cmd.includes('release') || cmd.includes('coating')) {
        window.switchPageSection('gallery');
        setTimeout(() => {
            if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
            if (window.selectGalleryAnimation) window.selectGalleryAnimation(med, 'DissolutionRelease');
        }, 250);
        if (statusEl) statusEl.textContent = `✅ Executed: Dissolution & Release (${med})`;
    } else if (cmd.includes('virtual') || cmd.includes('lab') || cmd.includes('equipment')) {
        window.switchPageSection('gallery');
        setTimeout(() => document.getElementById('virtual-lab-card')?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 260);
        if (statusEl) statusEl.textContent = `✅ Executed: Virtual Pharmaceutical Laboratory`;
    } else if (cmd.includes('presentation') || cmd.includes('present')) {
        window.startGuidedPresentation(med);
        if (statusEl) statusEl.textContent = `✅ Executed: Guided Presentation (${med})`;
    } else if (cmd.includes('stop') || cmd.includes('pause')) {
        window.stopGuidedPresentation();
        if (window.voicePause) window.voicePause();
        if (statusEl) statusEl.textContent = `⏸ Paused Presentation & Speech`;
    } else {
        if (statusEl) statusEl.textContent = `❓ Try: "explain composition", "open molecular visualization", "show atomic structure", "explain digestion", "open medicine comparison", "explain mechanism of action".`;
    }
};

// Automatic Guided Scientific Presentation Orchestrator
const PRES_STAGES = [
    ['overview', '1. Medicine Overview'],
    ['composition', '2. Formulation Composition'],
    ['formula', '3. Chemical Formulas'],
    ['molecule', '4. 3D Molecular Explorer'],
    ['atom', '5. Conceptual Atomic Cloud'],
    ['cross_section', '6. Tablet Cross-Section'],
    ['how_it_works', '7. Mechanism of Action'],
    ['digestion', '8. Digestion & Absorption'],
    ['metabolism', '9. Metabolism & Elimination'],
];

const presState = { active: false, paused: false, idx: 0, timer: 0, med: 'Acemiz' };

window.startGuidedPresentation = async function (medName) {
    const selVal = document.getElementById('pres-med-select')?.value;
    const med = ALL_MEDS.includes(medName) ? medName : (ALL_MEDS.includes(selVal) ? selVal : 'Acemiz');
    presState.med = med;
    presState.active = true;
    presState.paused = false;
    presState.idx = 0;

    window.switchPageSection('gallery');
    await new Promise(r => setTimeout(r, 250));
    if (window.selectGalleryMedicine) window.selectGalleryMedicine(med, false);
    if (window.loadScienceProfileForMedicine) await window.loadScienceProfileForMedicine(med);

    document.getElementById('pres-status-bar')?.classList.add('active');
    document.getElementById('nine-stage-science-hub')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    runPresentationStep();
};

function runPresentationStep() {
    if (!presState.active || presState.paused) return;
    clearTimeout(presState.timer);

    if (presState.idx >= PRES_STAGES.length) {
        finishGuidedPresentation();
        return;
    }
    const [stageKey, stageLabel] = PRES_STAGES[presState.idx];
    const lbl = document.getElementById('pres-step-label');
    if (lbl) lbl.textContent = `🎥 Guided Presentation (${presState.med}) · Stage ${presState.idx + 1}/9: ${stageLabel}`;

    let advanced = false;
    const advanceNext = () => {
        if (advanced || !presState.active || presState.paused) return;
        advanced = true;
        clearTimeout(presState.timer);
        presState.idx++;
        presState.timer = setTimeout(runPresentationStep, 450);
    };

    if (typeof window.selectScienceStage === 'function') {
        // Trigger 9-stage explorer & synchronized speech
        window.selectScienceStage(stageKey);
    }
    // Fallback auto-advance timer ensures presentation moves smoothly even if speech muted or headless browser skips TTS
    presState.timer = setTimeout(advanceNext, 4200);
}

async function finishGuidedPresentation() {
    presState.active = false;
    const lbl = document.getElementById('pres-step-label');
    if (lbl) lbl.textContent = `✅ Completed 9-Stage Presentation for ${presState.med}`;

    try {
        const res = await fetchJsonCached('/api/science-all');
        const p = res.medicines && res.medicines[presState.med];
        const host = document.getElementById('science-detail-panel');
        if (p && host) {
            const elim = (p.metabolismElimination || {}).elimination || {};
            host.innerHTML = `
                <div style="padding:12px;border-radius:10px;background:rgba(16,185,129,0.16);border:1.5px solid #10b981;">
                    <div style="font-size:0.95rem;font-weight:700;color:#6ee7b7;">🎓 Complete Scientific Summary — ${esc(p.medicine)} (${esc(p.brandName)})</div>
                    <div style="font-size:0.79rem;margin-top:6px;line-height:1.55;">
                        <div><strong>Generic &amp; Active Ingredients:</strong> ${esc(p.genericName)}</div>
                        <div><strong>Formulas &amp; MW:</strong> ${(p.activeMolecules || []).map(m => `${esc(m.shortLabel)}: ${esc(m.formula)} (${esc(m.molecularWeight)})`).join(' · ')}</div>
                        <div><strong>Mechanism:</strong> ${esc((p.mechanismOfAction || {}).biologicalEffect)}</div>
                        <div><strong>Elimination &amp; t1/2:</strong> ${esc(elim.renalPct)} | ${esc(elim.halfLife)}</div>
                        <div style="margin-top:6px;color:#fecaca;">⚠️ <strong>Safety Notice:</strong> ${esc(p.safetySummary)}</div>
                    </div>
                    <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;">
                        <button type="button" class="btn-pdf-export" onclick="window.downloadScientificPdf('${esc(p.medicine).replace(/'/g, "\\'")}')">📄 Download Complete Scientific PDF</button>
                    </div>
                </div>
            `;
        }
    } catch (_) {}
}

window.presentationControl = function (cmd) {
    if (cmd === 'pause') {
        presState.paused = true;
        clearTimeout(presState.timer);
        if (window.voicePause) window.voicePause();
    } else if (cmd === 'resume') {
        presState.paused = false;
        runPresentationStep();
    } else if (cmd === 'next') {
        clearTimeout(presState.timer);
        presState.idx = Math.min(PRES_STAGES.length, presState.idx + 1);
        presState.paused = false;
        runPresentationStep();
    } else if (cmd === 'prev') {
        clearTimeout(presState.timer);
        presState.idx = Math.max(0, presState.idx - 1);
        presState.paused = false;
        runPresentationStep();
    } else if (cmd === 'stop') {
        window.stopGuidedPresentation();
    }
};

window.togglePresentationFullscreen = function () {
    const target = document.getElementById('gallery-section') || document.getElementById('nine-stage-science-hub');
    if (!target) return;
    if (document.fullscreenElement) {
        document.exitFullscreen().catch(() => {});
    } else if (target.requestFullscreen) {
        target.requestFullscreen().catch(() => {});
    }
};

window.stopGuidedPresentation = function () {
    presState.active = false;
    presState.paused = false;
    clearTimeout(presState.timer);
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    document.getElementById('pres-status-bar')?.classList.remove('active');
};

// Auto-initialize Virtual Lab whenever user enters 3D Pharmaceutical Laboratory
const origSwitch = window.openPlatformSection || window.switchPageSection;
if (typeof origSwitch === 'function') {
    window.switchPageSection = window.openPlatformSection = function (section) {
        origSwitch(section);
        if (section === 'gallery') {
            const vCard = document.getElementById('virtual-lab-card');
            if (vCard && !vCard.classList.contains('hidden')) {
                setTimeout(() => window.initVirtualPharmLab(), 180);
            }
        }
    };
}
