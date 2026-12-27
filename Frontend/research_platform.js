/* ============================================================================
   AI-BASED MEDICINE IDENTIFICATION & PHARMACEUTICAL RESEARCH PLATFORM (UI JS)
   ============================================================================ */
(function () {
    'use strict';

    const ALL_MEDS = ['Acemiz', 'Meftal 250 DT', 'Melecobalamine', 'Montair', 'Zincovit'];
    const LS_HISTORY_KEY = 'med_ai_ident_history_v1';
    const LS_CONSENT_KEY = 'med_hist_save_thumbs';
    const LS_THEME_KEY   = 'med_ui_theme';

    // ── Performance Cache & Request Deduplication ────────────────────────────
    const CACHE = {
        json: new Map(),
        inflight: new Map(),
        scienceAll: null,
        comparisons: new Map(),
    };

    function resolveUrl(path) {
        if (typeof window.galResolveUrl === 'function') return window.galResolveUrl(path);
        return path;
    }

    async function cachedJsonFetch(path, forceRefresh = false) {
        const url = resolveUrl(path);
        if (!forceRefresh && CACHE.json.has(url)) {
            return CACHE.json.get(url);
        }
        if (!forceRefresh && CACHE.inflight.has(url)) {
            return CACHE.inflight.get(url);
        }
        const p = fetch(url)
            .then(async (res) => {
                if (!res.ok) {
                    let msg = 'HTTP ' + res.status;
                    try { const j = await res.json(); if (j && j.error) msg += ': ' + j.error; } catch (_) {}
                    throw new Error(msg);
                }
                const data = await res.json();
                CACHE.json.set(url, data);
                return data;
            })
            .finally(() => CACHE.inflight.delete(url));
        CACHE.inflight.set(url, p);
        return p;
    }
    window.cachedJsonFetch = cachedJsonFetch;

    function escHtml(s) {
        return String(s == null ? '' : s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    // ── State ────────────────────────────────────────────────────────────────
    const platformState = {
        lastPredictionPayload: null,
        lastUploadedDataUrl: null,
        lastUploadedName: null,
        lastQuality: null,
        researchMed: 'Acemiz',
        researchTab: 'dashboard', // 'dashboard' | 'compare'
        compareMedA: 'Acemiz',
        compareMedB: 'Montair',
        activeCompareElem: null,
        camStream: null,
    };

    // ── Theme Switcher (Light / Dark) ────────────────────────────────────────
    function applyTheme(theme) {
        const t = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', t);
        try { localStorage.setItem(LS_THEME_KEY, t); } catch (_) {}
        const btn = document.getElementById('theme-toggle-btn');
        if (btn) btn.textContent = t === 'dark' ? '☀️ Light Theme' : '🌙 Dark Theme';
    }

    window.togglePlatformTheme = function () {
        const cur = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
        applyTheme(cur === 'dark' ? 'light' : 'dark');
    };

    // ── Page Navigation Wrapper (3 Main Areas + Resource Pausing) ────────────
    window.openPlatformSection = function (section) {
        const sec = ['identifier', 'gallery', 'research', 'vr'].includes(section) ? section : 'identifier';
        const idSec  = document.getElementById('identifier-section');
        const galSec = document.getElementById('gallery-section');
        const resSec = document.getElementById('research-section');
        const vrSec  = document.getElementById('vr-section');

        const navId  = document.getElementById('nav-identifier');
        const navGal = document.getElementById('nav-gallery');
        const navRes = document.getElementById('nav-research');
        const navVr  = document.getElementById('nav-vr');

        if (idSec)  idSec.classList.toggle('hidden', sec !== 'identifier');
        if (galSec) galSec.classList.toggle('hidden', sec !== 'gallery');
        if (resSec) resSec.classList.toggle('hidden', sec !== 'research');
        if (vrSec)  vrSec.classList.toggle('hidden', sec !== 'vr');

        if (navId)  navId.classList.toggle('active', sec === 'identifier');
        if (navGal) navGal.classList.toggle('active', sec === 'gallery');
        if (navRes) navRes.classList.toggle('active', sec === 'research');
        if (navVr)  navVr.classList.toggle('active', sec === 'vr');

        // Stop camera stream when leaving AI Lab
        if (sec !== 'identifier') stopCameraStream();

        // Preserve existing Three.js GPU pausing & gallery lazy loading
        if (window.setGalleryActive) window.setGalleryActive(sec === 'gallery');
        if (sec === 'gallery' && window.syncMolLoop) window.syncMolLoop();
        if (sec !== 'gallery' && window.syncCompLoop) window.syncCompLoop();
        if (window.vrSetActive) window.vrSetActive(sec === 'vr');

        if (sec === 'gallery' && typeof window.ensureGalleryLoadedForCurrent === 'function') {
            window.ensureGalleryLoadedForCurrent();
        }
        if (sec === 'research') {
            if (window._currentMedicineName && ALL_MEDS.includes(window._currentMedicineName)) {
                platformState.researchMed = window._currentMedicineName;
            }
            initResearchCentre();
        }
    };

    // Keep global switchPageSection compatible
    window.switchPageSection = window.openPlatformSection;

    window.openManufacturingAnimation = async function (medName) {
        const targetMed = ALL_MEDS.includes(medName) ? medName : (window._currentMedicineName || 'Acemiz');
        window.openPlatformSection('gallery');
        const waitStart = Date.now();
        while (Date.now() - waitStart < 4500) {
            const btn = document.querySelector(`.gal-anim-item[data-med="${targetMed}"][data-anim="Manufacturing"]`) ||
                        Array.from(document.querySelectorAll('#gal-anim-list button')).find(b => b.textContent.includes('Manufacturing'));
            if (typeof window.selectGalleryMedicine === 'function' && window._galleryManifestReady) {
                await window.selectGalleryMedicine(targetMed, false);
                if (typeof window.playGalleryAnimation === 'function') {
                    await window.playGalleryAnimation(targetMed, 'Manufacturing');
                }
                const viewerShell = document.getElementById('gallery-viewer-shell');
                if (viewerShell) viewerShell.scrollIntoView({ behavior: 'smooth', block: 'center' });
                return;
            }
            if (btn) {
                btn.click();
                return;
            }
            await new Promise(r => setTimeout(r, 150));
        }
    };

    // ── Live Camera Capture ──────────────────────────────────────────────────
    function stopCameraStream() {
        if (platformState.camStream) {
            platformState.camStream.getTracks().forEach(t => t.stop());
            platformState.camStream = null;
        }
        const vid = document.getElementById('camera-video');
        if (vid) vid.srcObject = null;
        const panel = document.getElementById('camera-panel');
        if (panel) panel.classList.remove('active');
    }
    window.closeCameraCapture = stopCameraStream;

    window.openCameraCapture = async function () {
        const panel = document.getElementById('camera-panel');
        const vid = document.getElementById('camera-video');
        const statusEl = document.getElementById('camera-status');
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            alert('Live camera access is unavailable in this browser context. Please use file upload instead.');
            return;
        }
        stopCameraStream();
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 960 } },
                audio: false,
            });
            platformState.camStream = stream;
            if (vid) vid.srcObject = stream;
            if (panel) panel.classList.add('active');
            if (statusEl) statusEl.textContent = 'Camera ready — hold medicine strip steady in good lighting.';
        } catch (err) {
            alert('Camera permission denied or no camera device detected: ' + (err.message || err));
        }
    };

    window.captureCameraPhoto = function () {
        const vid = document.getElementById('camera-video');
        if (!vid || !vid.videoWidth) {
            alert('Camera feed not ready yet.');
            return;
        }
        const canvas = document.createElement('canvas');
        canvas.width = vid.videoWidth;
        canvas.height = vid.videoHeight;
        canvas.getContext('2d').drawImage(vid, 0, 0, canvas.width, canvas.height);
        canvas.toBlob((blob) => {
            if (!blob) return;
            const file = new File([blob], `camera_capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
            const dt = new DataTransfer();
            dt.items.add(file);
            const input = document.getElementById('imageInput');
            if (input) input.files = dt.files;
            stopCameraStream();
            if (typeof window.showPreview === 'function') window.showPreview(file);
        }, 'image/jpeg', 0.92);
    };

    // ── Pre-Classification Image Quality Analysis ────────────────────────────
    window.runPreClassificationQualityCheck = async function (file, dataUrl, fileName) {
        platformState.lastUploadedDataUrl = dataUrl;
        platformState.lastUploadedName = fileName || (file && file.name) || 'uploaded_image.jpg';
        platformState.lastQuality = null;
        platformState.lastTabletGate = null;
        platformState.lastTabletFileSig = `${file.name}:${file.size}:${file.lastModified}`;

        const qPanel = document.getElementById('quality-check-panel');
        if (!qPanel || !file) return;
        qPanel.className = 'show q-fair';
        qPanel.innerHTML = '⏳ Verifying medicine tablet / strip &amp; checking image quality before scan…';

        const p = (async () => {
            try {
                const uploadFile = typeof window.prepareUploadImageForApi === 'function'
                    ? await window.prepareUploadImageForApi(file)
                    : file;
                const makeInit = () => {
                    const fd = new FormData();
                    fd.append('image', uploadFile);
                    return { method: 'POST', body: fd };
                };
                const res = typeof window.fetchWithRetry502 === 'function'
                    ? await window.fetchWithRetry502('/api/quality-check', makeInit)
                    : await fetch(resolveUrl('/api/quality-check'), makeInit());
                if (!res.ok) throw new Error('HTTP ' + res.status);
                const json = await res.json();
                const q = json.quality;
                const tg = json.tabletGate || { isTabletImage: true, reasons: [] };
                platformState.lastQuality = q;
                platformState.lastTabletGate = tg;
                renderQualityPanel(q, tg);
                return json;
            } catch (err) {
                qPanel.className = 'show q-fair';
                qPanel.innerHTML = 'ℹ️ Pre-upload image quality check unavailable (' + escHtml(err.message) + ').';
                return null;
            }
        })();
        platformState.lastQualityPromise = p;
        return p;
    };
    window.getTabletGateState = function () {
        return {
            sig: platformState.lastTabletFileSig,
            gate: platformState.lastTabletGate,
            promise: platformState.lastQualityPromise,
        };
    };

    function renderQualityPanel(q, tg = null) {
        const qPanel = document.getElementById('quality-check-panel');
        if (!qPanel || !q) return;
        const gateBlocked = tg && tg.isTabletImage === false;
        const cls = gateBlocked ? 'q-poor' : (q.status === 'good' ? 'q-good' : (q.status === 'fair' ? 'q-fair' : 'q-poor'));
        qPanel.className = 'show ' + cls;
        const headline = gateBlocked
            ? '⛔ Non-Tablet Image Detected — Only medicine tablets or blister strips can be scanned:'
            : (q.status === 'good'
                ? '✅ Tablet / Blister Image Quality: Good — sharp edges & balanced lighting.'
                : (q.status === 'fair' ? '⚠️ Image Quality Warning (Fair):' : '🛑 Poor Image Quality Detected — retake photo for reliable prediction:'));
        const gateLines = (gateBlocked && tg.reasons && tg.reasons.length)
            ? tg.reasons.map(r => `<li><strong>${escHtml(r)}</strong></li>`).join('')
            : '';
        const warnList = (gateLines || (q.warnings || []).length)
            ? '<ul style="margin:4px 0 0 18px;">' + gateLines + (q.warnings || []).map(w => `<li>${escHtml(w.message)}</li>`).join('') + '</ul>'
            : '';
        qPanel.innerHTML = `
            <div><strong>${headline}</strong></div>
            ${warnList}
            <div class="q-metrics-chips">
                <span class="q-chip">📐 ${escHtml(q.width)}×${escHtml(q.height)} px</span>
                <span class="q-chip">🔍 Sharpness: ${escHtml(q.sharpnessScore)}</span>
                <span class="q-chip">💡 Brightness: ${escHtml(q.brightnessMean)}/255</span>
                <span class="q-chip">🎚 Contrast: ${escHtml(q.contrastStd)}</span>
            </div>
        `;
    }

    // ── AI Prediction Diagnostics Renderer (Top-3 + Rejection + XAI + History) ─
    window.handleEnhancedPredictionResult = function (data, imgDataUrl, fileName) {
        platformState.lastPredictionPayload = data;
        if (imgDataUrl) platformState.lastUploadedDataUrl = imgDataUrl;
        if (fileName) platformState.lastUploadedName = fileName;
        if (data.quality) renderQualityPanel(data.quality);

        const diagCard = document.getElementById('ai-diagnostics-card');
        if (!diagCard) return;
        diagCard.classList.add('visible');

        const top3 = data.top_predictions || [];
        const rej = data.rejection || {};
        const xai = data.explanation || {};

        let alertHtml = '';
        if (data.rejected) {
            alertHtml = `
                <div class="rejection-alert-box">
                    <strong>🚫 Scan Blocked — Not a Recognized Medicine Tablet or Blister Strip</strong>
                    <div style="margin-top:4px;">${(rej.reasons || []).map(r => `• ${escHtml(r)}`).join('<br/>')}</div>
                    <div style="margin-top:6px;">${escHtml(rej.modelScopeWarning || 'Only medicine tablets or blister packs are scanned. No medicine name has been predicted.')}</div>
                </div>
            `;
            diagCard.innerHTML = `
                <div class="card-title"><span>🛡️</span> Tablet Validation Guard</div>
                ${alertHtml}
            `;
            saveIdentificationHistoryRecord(data, imgDataUrl, fileName);
            return;
        }
        if (data.low_confidence) {
            alertHtml = `
                <div class="lowconf-alert-box">
                    <strong>⚠️ Narrow Margin / Lower Confidence Prediction</strong> — The margin between Rank #1 and #2 is small
                    (${escHtml(rej.metrics && rej.metrics.marginGapToSecond)}). Compare Top-3 candidates and verify the printed strip text carefully.
                </div>
            `;
        }

        const top3Html = top3.map(item => `
            <div class="top3-row ${item.rank === 1 ? 'rank-1' : ''}">
                <div class="top3-row-head">
                    <span>#${item.rank} · <strong>${escHtml(item.medicine)}</strong> ${item.rank === 1 && !data.rejected ? '🏆' : ''}</span>
                    <span>Margin: <strong>${escHtml(item.decisionScore)}</strong> (${escHtml(item.relativeStrengthPct)}%)</span>
                </div>
                <div class="top3-bar-track">
                    <div class="top3-bar-fill" style="width:${Math.max(4, Math.min(100, Number(item.relativeStrengthPct) || 0))}%;"></div>
                </div>
            </div>
        `).join('');

        const activeMedForActions = !data.rejected && ALL_MEDS.includes(data.predicted_medicine)
            ? data.predicted_medicine
            : (ALL_MEDS.includes(data.closest_medicine) ? data.closest_medicine : 'Acemiz');

        const safeMedArg = activeMedForActions.replace(/\\/g, '\\\\').replace(/'/g, "\\'");

        diagCard.innerHTML = `
            <div class="card-title"><span>🧠</span> AI Diagnostics, Top-3 Margins &amp; Explainability</div>
            ${alertHtml}
            <div style="font-size:0.78rem;font-weight:700;color:var(--navy);margin-bottom:4px;">Top-3 LinearSVC Decision Scores</div>
            <div class="top3-list">${top3Html}</div>
            <div style="font-size:0.70rem;color:var(--text-muted);margin-top:6px;">
                ℹ️ ${escHtml(data.score_disclaimer || 'Decision scores are uncalibrated SVM hyperplane margins, not calibrated probabilities.')}
            </div>

            ${xai.heatmapDataUrl ? `
            <div style="margin-top:14px;padding-top:12px;border-top:1px solid var(--border);">
                <div style="font-size:0.78rem;font-weight:700;color:var(--navy);">
                    🔍 Explainable AI — Feature Attribution Overlay (${escHtml(xai.targetClass)})
                </div>
                <div class="q-metrics-chips" style="margin:6px 0;">
                    <span class="q-chip">📐 Edge/Shape (HOG 15×15): ${escHtml(xai.hogContributionPct)}%</span>
                    <span class="q-chip">🎨 RGB Color Profile: ${escHtml(xai.colorContributionPct)}%</span>
                </div>
                <div class="xai-grid">
                    <div class="xai-img-box">
                        ${platformState.lastUploadedDataUrl ? `<img src="${platformState.lastUploadedDataUrl}" alt="Uploaded input" />` : ''}
                        <div class="xai-img-caption">Original Uploaded Input</div>
                    </div>
                    <div class="xai-img-box">
                        <img src="${xai.heatmapDataUrl}" alt="SVM attribution heatmap" />
                        <div class="xai-img-caption">Warm zones = high positive SVM evidence</div>
                    </div>
                </div>
                <div style="font-size:0.70rem;color:var(--text-muted);margin-top:6px;">
                    ⚠️ ${escHtml(xai.disclaimer || 'Explanatory saliency visualization only; does not verify chemical identity.')}
                </div>
            </div>` : ''}

            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;">
                <button type="button" class="btn-pdf-export" onclick="window.downloadScientificPdf('${safeMedArg}')">
                    📄 Download Scientific PDF Report
                </button>
                <button type="button" class="btn-gal-ctrl" onclick="window.openManufacturingAnimation('${safeMedArg}')">
                    🏭 9-Stage Manufacturing 3D
                </button>
                <button type="button" class="btn-gal-ctrl" onclick="window.openCompareWithMedicine('${safeMedArg}')">
                    ⚖️ Compare in Research Centre
                </button>
            </div>
        `;

        // Log to browser Identification History
        saveIdentificationHistoryRecord(data, imgDataUrl, fileName);
    };

    window.inspectClosestMedicineAnyway = function (medName) {
        if (!ALL_MEDS.includes(medName)) return;
        if (window.updateTabletColor) window.updateTabletColor(medName);
        if (typeof window.updateInfoCard === 'function') window.updateInfoCard(medName);
        if (window.renderSafetyGuide) window.renderSafetyGuide(medName);
        const remEl = document.getElementById('rem-medicine');
        if (remEl) remEl.value = medName;
    };

    window.openCompareWithMedicine = function (medName) {
        platformState.compareMedA = ALL_MEDS.includes(medName) ? medName : 'Acemiz';
        platformState.compareMedB = ALL_MEDS.find(m => m !== platformState.compareMedA) || 'Montair';
        platformState.researchTab = 'compare';
        platformState.researchMed = platformState.compareMedA;
        window.openPlatformSection('research');
    };

    // ── Identification History (localStorage with Consent Guard) ─────────────
    function isThumbConsentGranted() {
        try { return localStorage.getItem(LS_CONSENT_KEY) === '1'; } catch (_) { return false; }
    }

    function readHistory() {
        try {
            const raw = localStorage.getItem(LS_HISTORY_KEY);
            const arr = raw ? JSON.parse(raw) : [];
            return Array.isArray(arr) ? arr : [];
        } catch (_) { return []; }
    }

    function writeHistory(list) {
        try {
            localStorage.setItem(LS_HISTORY_KEY, JSON.stringify(list.slice(0, 40)));
        } catch (err) {
            console.warn('Could not persist history in localStorage:', err);
        }
    }

    function createSmallThumbDataUrl(srcUrl) {
        return new Promise((resolve) => {
            if (!srcUrl) return resolve(null);
            const im = new Image();
            im.onload = () => {
                try {
                    const c = document.createElement('canvas');
                    const r = Math.min(96 / im.width, 96 / im.height, 1);
                    c.width = Math.max(1, Math.round(im.width * r));
                    c.height = Math.max(1, Math.round(im.height * r));
                    c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
                    resolve(c.toDataURL('image/jpeg', 0.65));
                } catch (_) { resolve(null); }
            };
            im.onerror = () => resolve(null);
            im.src = srcUrl;
        });
    }

    async function saveIdentificationHistoryRecord(data, imgDataUrl, fileName) {
        const top1 = (data.top_predictions && data.top_predictions[0]) || {};
        const allowThumb = isThumbConsentGranted();
        const thumb = allowThumb ? await createSmallThumbDataUrl(imgDataUrl) : null;
        const rec = {
            id: 'hist_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
            medicine: data.predicted_medicine || 'Unknown Medicine',
            closest: data.closest_medicine || '',
            rejected: Boolean(data.rejected),
            score: top1.decisionScore != null ? top1.decisionScore : null,
            strengthPct: top1.relativeStrengthPct != null ? top1.relativeStrengthPct : null,
            fileName: fileName || 'medicine_photo.jpg',
            timestamp: new Date().toISOString(),
            thumbDataUrl: thumb,
        };
        const list = readHistory();
        list.unshift(rec);
        writeHistory(list);
        renderHistoryList();
    }

    window.toggleHistoryConsent = function (checked) {
        try { localStorage.setItem(LS_CONSENT_KEY, checked ? '1' : '0'); } catch (_) {}
        if (!checked) {
            // Strip stored thumbnails immediately when user revokes consent
            const cleaned = readHistory().map(r => Object.assign({}, r, { thumbDataUrl: null }));
            writeHistory(cleaned);
            renderHistoryList();
        }
    };

    window.deleteHistoryRecord = function (id) {
        writeHistory(readHistory().filter(r => r.id !== id));
        renderHistoryList();
    };

    window.clearCompleteHistory = function () {
        if (!readHistory().length) return;
        writeHistory([]);
        renderHistoryList();
    };

    window.openHistoryRecordIn3D = function (medName) {
        if (!ALL_MEDS.includes(medName)) return;
        if (window.updateTabletColor) window.updateTabletColor(medName);
        if (typeof window.updateInfoCard === 'function') window.updateInfoCard(medName);
        if (window.renderSafetyGuide) window.renderSafetyGuide(medName);
        const sel = document.getElementById('viewer-med-select');
        if (sel) sel.value = medName;
        const viewer = document.getElementById('viewer-container');
        if (viewer) viewer.scrollIntoView({ behavior: 'smooth', block: 'center' });
    };

    function renderHistoryList() {
        const listEl = document.getElementById('history-grid');
        if (!listEl) return;
        const q = (document.getElementById('hist-search')?.value || '').trim().toLowerCase();
        const flt = document.getElementById('hist-filter')?.value || 'ALL';
        const items = readHistory().filter(r => {
            if (flt === 'UNKNOWN' && !r.rejected) return false;
            if (flt !== 'ALL' && flt !== 'UNKNOWN' && r.medicine !== flt) return false;
            if (q) {
                const hay = `${r.medicine} ${r.closest} ${r.fileName} ${r.timestamp}`.toLowerCase();
                if (!hay.includes(q)) return false;
            }
            return true;
        });

        if (!items.length) {
            listEl.innerHTML = `<div style="font-size:0.80rem;color:var(--text-muted);padding:8px 0;">No identification history records match the current filter. Upload a medicine image above to record one.</div>`;
            return;
        }

        listEl.innerHTML = items.map(r => {
            const dt = new Date(r.timestamp);
            const dtStr = isNaN(dt.getTime()) ? r.timestamp : dt.toLocaleString();
            const target3d = ALL_MEDS.includes(r.medicine) ? r.medicine : (ALL_MEDS.includes(r.closest) ? r.closest : '');
            const safeTarget = target3d.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
            return `
                <div class="history-item">
                    ${r.thumbDataUrl
                        ? `<img class="history-thumb" src="${r.thumbDataUrl}" alt="${escHtml(r.medicine)}" />`
                        : `<div class="history-thumb">${r.rejected ? '🚫' : '💊'}</div>`}
                    <div class="history-meta">
                        <div style="font-weight:700;color:${r.rejected ? '#ef4444' : 'var(--navy)'};">
                            ${escHtml(r.medicine)}
                        </div>
                        <div style="color:var(--text-muted);font-size:0.70rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                            📄 ${escHtml(r.fileName)}
                        </div>
                        <div style="font-size:0.71rem;margin-top:2px;">
                            Score: <strong>${r.score != null ? escHtml(r.score) : '—'}</strong>
                            ${r.strengthPct != null ? `(${escHtml(r.strengthPct)}% rel.)` : ''}
                        </div>
                        <div style="font-size:0.68rem;color:var(--text-muted);">🕒 ${escHtml(dtStr)}</div>
                        <div class="history-actions">
                            ${target3d ? `<button type="button" class="btn-mini primary" onclick="window.openHistoryRecordIn3D('${safeTarget}')">👁 Open 3D</button>` : ''}
                            ${target3d ? `<button type="button" class="btn-mini" onclick="window.downloadScientificPdf('${safeTarget}')">📄 PDF</button>` : ''}
                            <button type="button" class="btn-mini danger" onclick="window.deleteHistoryRecord('${escHtml(r.id)}')">🗑 Delete</button>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    }
    window.renderHistoryList = renderHistoryList;

    // ── PDF Report Generator Trigger ─────────────────────────────────────────
    window.downloadScientificPdf = async function (medName) {
        const target = ALL_MEDS.includes(medName) ? medName : (platformState.researchMed || window._currentMedicineName || 'Acemiz');
        if (typeof window.showToast === 'function') window.showToast('📄 Generating scientific PDF report for ' + target + '…', 3500);
        try {
            const payload = { medicine: target };
            if (platformState.lastPredictionPayload) {
                const lp = platformState.lastPredictionPayload;
                if (lp.predicted_medicine === target || lp.closest_medicine === target) {
                    payload.aiPayload = lp;
                    payload.uploadedImageDataUrl = platformState.lastUploadedDataUrl;
                }
            }
            const res = await fetch(resolveUrl('/api/report/pdf'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            if (!res.ok) throw new Error('HTTP ' + res.status);
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${target.toLowerCase().replace(/\s+/g, '_')}_scientific_report.pdf`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 4000);
            if (typeof window.showToast === 'function') window.showToast('✅ Downloaded ' + target + ' PDF report!', 3500);
        } catch (err) {
            alert('Failed to generate PDF report: ' + (err.message || err));
        }
    };

    // ── Section C: Scientific Research Centre & Comparison Engine ────────────
    async function initResearchCentre() {
        updateResearchSubTabs();
        if (!CACHE.scienceAll) {
            try {
                const res = await cachedJsonFetch('/api/science-all');
                CACHE.scienceAll = res.medicines || {};
            } catch (err) {
                const dash = document.getElementById('res-dashboard-body');
                if (dash) dash.innerHTML = `<div class="rejection-alert-box">Failed to load verified scientific catalog: ${escHtml(err.message)}</div>`;
                return;
            }
        }
        if (platformState.researchTab === 'compare') {
            await renderComparisonView();
        } else {
            renderResearchDashboard(platformState.researchMed);
        }
    }

    function updateResearchSubTabs() {
        const isCmp = platformState.researchTab === 'compare';
        document.getElementById('subtab-dashboard')?.classList.toggle('active', !isCmp);
        document.getElementById('subtab-compare')?.classList.toggle('active', isCmp);
        document.getElementById('subtab-interactions')?.classList.remove('active');
        document.getElementById('subtab-graph')?.classList.remove('active');
        document.getElementById('res-dashboard-view')?.classList.toggle('hidden', isCmp);
        document.getElementById('res-compare-view')?.classList.toggle('hidden', !isCmp);
        document.getElementById('res-interactions-view')?.classList.add('hidden');
        document.getElementById('res-graph-view')?.classList.add('hidden');
    }

    window.switchResearchSubTab = function (tab) {
        platformState.researchTab = tab === 'compare' ? 'compare' : 'dashboard';
        initResearchCentre();
    };

    window.selectResearchMedicine = function (med) {
        platformState.researchMed = med;
        renderResearchDashboard(med);
    };

    function renderResearchDashboard(medName) {
        const p = CACHE.scienceAll && CACHE.scienceAll[medName];
        const medStrip = document.getElementById('res-med-pills');
        if (medStrip) {
            medStrip.innerHTML = ALL_MEDS.map(m => {
                const safe = m.replace(/'/g, "\\'");
                return `<button type="button" class="med-pill-btn ${m === medName ? 'active' : ''}" onclick="window.selectResearchMedicine('${safe}')">${escHtml(m)}</button>`;
            }).join('');
        }
        const body = document.getElementById('res-dashboard-body');
        if (!body || !p) return;

        const safeMed = medName.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
        const safety = p.safety || {};
        const elim = (p.metabolismElimination || {}).elimination || {};
        const moa = p.mechanismOfAction || {};

        const molCards = (p.activeMolecules || []).map(m => {
            const elemPills = (m.elements || []).map(e =>
                `<span class="q-chip">${escHtml(e.symbol)} (${escHtml(e.atomicNumber)}) × ${escHtml(e.count)}</span>`
            ).join('');
            return `
                <div class="mol-cmp-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                        <strong style="color:${escHtml(m.moleculeColorHex || '#38bdf8')};font-size:0.86rem;">● ${escHtml(m.name)}</strong>
                        <span class="q-chip">${escHtml(m.formula)} · ${escHtml(m.molecularWeight)}</span>
                    </div>
                    <div style="margin-top:4px;color:var(--text-muted);">${escHtml(m.role)} — <strong>${escHtml(m.strength)}</strong></div>
                    <div style="margin-top:4px;"><strong>IUPAC:</strong> ${escHtml(m.iupacName || 'N/A')}</div>
                    <div style="margin-top:4px;">Atoms: <strong>${escHtml(m.atomCount)}</strong> | Bonds: <strong>${escHtml(m.bondCount)}</strong> | TPSA: <strong>${escHtml(m.tpsa ?? 'N/A')} Å²</strong></div>
                    <div class="q-metrics-chips" style="margin-top:6px;">${elemPills}</div>
                </div>
            `;
        }).join('');

        body.innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
                <div>
                    <h3 style="margin:0;font-size:1.12rem;color:var(--navy);">${escHtml(p.medicine)} — ${escHtml(p.brandName)}</h3>
                    <div style="font-size:0.78rem;color:var(--text-muted);">${escHtml(p.genericName)} · ${escHtml(p.category)}</div>
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                    <button type="button" class="btn-pdf-export" onclick="window.downloadScientificPdf('${safeMed}')">📄 Export ${escHtml(medName)} PDF</button>
                    <button type="button" class="btn-gal-ctrl" onclick="window.openCompareWithMedicine('${safeMed}')">⚖️ Compare</button>
                    <button type="button" class="btn-gal-ctrl" onclick="window.openManufacturingAnimation('${safeMed}')">🏭 Manufacturing 3D</button>
                </div>
            </div>

            <div class="res-two-col">
                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:10px;"><span>💊</span> Formulation &amp; Excipients</div>
                    <div style="font-size:0.79rem;line-height:1.55;">
                        <div><strong>Dosage Form:</strong> ${escHtml(p.dosageForm)}</div>
                        <div style="margin-top:4px;"><strong>Appearance:</strong> ${escHtml(p.tabletAppearance)}</div>
                        <div style="margin-top:4px;"><strong>Strip Layout:</strong> ${escHtml(p.tabletCountPerStrip)} (${escHtml(p.stripType)})</div>
                        <div style="margin-top:6px;"><strong>Verified Active / Excipients Note:</strong> ${escHtml(safety.excipientsSummary)}</div>
                        <div style="margin-top:4px;color:var(--text-muted);font-size:0.73rem;">${escHtml(p.unverifiedExcipientsNote || '')}</div>
                    </div>
                </div>

                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:10px;"><span>📊</span> Active Molecule Metrics Chart</div>
                    <div class="chart-canvas-wrap">
                        <canvas id="res-mol-chart" width="520" height="215"></canvas>
                    </div>
                </div>
            </div>

            <div class="card" style="padding:16px;margin-bottom:18px;">
                <div class="card-title" style="margin-bottom:10px;"><span>🧬</span> Active Ingredients, Chemical Formulas &amp; Atomic Breakdown</div>
                ${molCards}
            </div>

            <div class="card" style="padding:16px;margin-bottom:18px;">
                <div class="card-title" style="margin-bottom:6px;"><span>🩸</span> Pharmacokinetics (ADME) &amp; Mechanism of Action</div>
                <div style="font-size:0.80rem;margin-bottom:8px;"><strong>${escHtml(moa.title)}:</strong> ${escHtml(moa.biologicalEffect)}</div>
                <div class="adme-cards-grid">
                    <div class="adme-box">
                        <h4>A · Absorption &amp; Disintegration</h4>
                        <div>${escHtml(p.disintegrationBehavior)}</div>
                        <div style="margin-top:5px;"><strong>Profile:</strong> ${escHtml(safety.absorptionSummary)}</div>
                    </div>
                    <div class="adme-box">
                        <h4>D · Distribution &amp; Targets</h4>
                        <ul>${(moa.targets || []).map(t => `<li>${escHtml(t)}</li>`).join('')}</ul>
                    </div>
                    <div class="adme-box">
                        <h4>M · Hepatic Metabolism</h4>
                        <ul>${((p.metabolismElimination || {}).liverPathways || []).map(l => `<li>${escHtml(l)}</li>`).join('')}</ul>
                    </div>
                    <div class="adme-box">
                        <h4>E · Elimination &amp; Half-Life</h4>
                        <div><strong>Renal:</strong> ${escHtml(elim.renalPct)}</div>
                        <div style="margin-top:3px;"><strong>Fecal/Bile:</strong> ${escHtml(elim.fecalPct)}</div>
                        <div style="margin-top:3px;"><strong>t1/2:</strong> ${escHtml(elim.halfLife)}</div>
                    </div>
                </div>
            </div>

            <div class="res-two-col">
                <div class="sg-color-box sg-box-red">
                    <h3>🔴 Contraindications &amp; Consult Doctor</h3>
                    <h4>Must Avoid:</h4>
                    <ul>${(safety.mustAvoid || []).map(x => `<li>${escHtml(x)}</li>`).join('')}</ul>
                    <h4>Consult Doctor First:</h4>
                    <ul>${(safety.consultDoctorFirst || []).map(x => `<li>${escHtml(x)}</li>`).join('')}</ul>
                </div>
                <div class="sg-color-box sg-box-yellow">
                    <h3>🟡 Interactions, Side Effects &amp; References</h3>
                    <h4>Key Interactions:</h4>
                    <ul>${(safety.interactions || []).map(x => `<li>${escHtml(x)}</li>`).join('')}</ul>
                    <h4>Common Side Effects:</h4>
                    <ul>${(safety.commonSideEffects || []).map(x => `<li>${escHtml(x)}</li>`).join('')}</ul>
                    <h4>Official Sources:</h4>
                    <ul>${(p.sources || []).map(s => `<li><a href="${escHtml(s.url)}" target="_blank" rel="noopener noreferrer">${escHtml(s.label)}</a></li>`).join('')}</ul>
                </div>
            </div>
        `;

        drawResearchMoleculeChart(p.activeMolecules || []);
    }

    function drawResearchMoleculeChart(molecules) {
        const canvas = document.getElementById('res-mol-chart');
        if (!canvas || !canvas.getContext) return;
        const ctx = canvas.getContext('2d');
        const W = canvas.width, H = canvas.height;
        ctx.clearRect(0, 0, W, H);
        ctx.fillStyle = '#0b1322';
        ctx.fillRect(0, 0, W, H);

        if (!molecules.length) {
            ctx.fillStyle = '#94a3b8';
            ctx.font = '13px Poppins, Arial';
            ctx.fillText('No single-molecule weights available', 24, H / 2);
            return;
        }

        const padL = 52, padB = 34, padT = 26, padR = 20;
        const plotW = W - padL - padR, plotH = H - padT - padB;
        const maxVal = Math.max(100, ...molecules.map(m => Math.max(m.molecularWeightNumeric || 0, m.atomCount || 0, m.tpsa || 0))) * 1.15;

        ctx.strokeStyle = 'rgba(148,163,184,0.22)';
        ctx.lineWidth = 1;
        for (let i = 0; i <= 4; i++) {
            const y = padT + (plotH * i) / 4;
            ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
            ctx.fillStyle = '#94a3b8'; ctx.font = '10px Poppins, Arial';
            ctx.fillText(Math.round(maxVal * (1 - i / 4)), 6, y + 3);
        }

        const grpW = plotW / molecules.length;
        const barW = Math.min(26, grpW / 4.2);
        molecules.forEach((m, idx) => {
            const gx = padL + idx * grpW + grpW * 0.16;
            const vals = [
                { val: m.molecularWeightNumeric || 0, col: '#38bdf8', lbl: 'MW' },
                { val: m.atomCount || 0, col: '#34d399', lbl: 'Atoms' },
                { val: m.tpsa || 0, col: '#f59e0b', lbl: 'TPSA' },
            ];
            vals.forEach((v, j) => {
                const bh = (v.val / maxVal) * plotH;
                const x = gx + j * (barW + 5);
                const y = padT + plotH - bh;
                ctx.fillStyle = v.col;
                ctx.fillRect(x, y, barW, bh);
                ctx.fillStyle = '#f8fafc';
                ctx.font = '9px Poppins, Arial';
                ctx.fillText(Math.round(v.val), x, y - 4);
            });
            ctx.fillStyle = '#e2e8f0';
            ctx.font = '11px Poppins, Arial';
            ctx.fillText(String(m.shortLabel || m.name).slice(0, 16), gx, H - 10);
        });

        // Legend
        [['MW (g/mol)', '#38bdf8', W - 265], ['Atoms', '#34d399', W - 170], ['TPSA (A²)', '#f59e0b', W - 95]].forEach(([t, c, lx]) => {
            ctx.fillStyle = c; ctx.fillRect(lx, 8, 10, 10);
            ctx.fillStyle = '#cbd5e1'; ctx.font = '10px Poppins, Arial'; ctx.fillText(t, lx + 14, 17);
        });
    }

    // ── Side-by-Side Medicine Comparison Engine ──────────────────────────────
    window.onComparisonSelectionChange = function () {
        const a = document.getElementById('cmp-select-a')?.value;
        const b = document.getElementById('cmp-select-b')?.value;
        if (a) platformState.compareMedA = a;
        if (b) platformState.compareMedB = b;
        platformState.activeCompareElem = null;
        renderComparisonView();
    };

    window.swapComparisonMedicines = function () {
        const tmp = platformState.compareMedA;
        platformState.compareMedA = platformState.compareMedB;
        platformState.compareMedB = tmp;
        platformState.activeCompareElem = null;
        renderComparisonView();
    };

    window.toggleComparisonElementHighlight = function (sym) {
        platformState.activeCompareElem = platformState.activeCompareElem === sym ? null : sym;
        renderComparisonView();
    };

    async function renderComparisonView() {
        const selA = document.getElementById('cmp-select-a');
        const selB = document.getElementById('cmp-select-b');
        if (selA) selA.value = platformState.compareMedA;
        if (selB) selB.value = platformState.compareMedB;

        const out = document.getElementById('res-compare-body');
        if (!out) return;
        out.innerHTML = `<div style="font-size:0.82rem;color:var(--text-muted);padding:12px;">⏳ Loading verified pharmaceutical comparison…</div>`;

        const key = `${platformState.compareMedA}|${platformState.compareMedB}`;
        let cmp = CACHE.comparisons.get(key);
        if (!cmp) {
            try {
                cmp = await cachedJsonFetch(`/api/compare?med_a=${encodeURIComponent(platformState.compareMedA)}&med_b=${encodeURIComponent(platformState.compareMedB)}`);
                CACHE.comparisons.set(key, cmp);
            } catch (err) {
                out.innerHTML = `<div class="rejection-alert-box">Comparison API error: ${escHtml(err.message)}</div>`;
                return;
            }
        }

        const pa = cmp.medicineA, pb = cmp.medicineB;
        const ma = cmp.metricsA, mb = cmp.metricsB;
        const elemFocus = platformState.activeCompareElem;

        // Collect all unique element symbols present in either medicine
        const elemSet = new Set();
        [...(pa.activeMolecules || []), ...(pb.activeMolecules || [])].forEach(m => {
            (m.elements || []).forEach(e => elemSet.add(e.symbol));
        });
        const elemChipsHtml = Array.from(elemSet).map(sym =>
            `<button type="button" class="elem-highlight-chip ${elemFocus === sym ? 'active' : ''}" onclick="window.toggleComparisonElementHighlight('${escHtml(sym)}')">⚛️ ${escHtml(sym)}</button>`
        ).join('');

        const renderMolSide = (medObj) => (medObj.activeMolecules || []).map(m => {
            const matched = elemFocus && (m.elements || []).some(e => e.symbol === elemFocus);
            const elemSummary = (m.elements || []).map(e => {
                const isHit = elemFocus === e.symbol;
                return `<span class="q-chip" style="${isHit ? 'background:#0284c7;color:#fff;' : ''}">${escHtml(e.symbol)}×${escHtml(e.count)}</span>`;
            }).join('');
            return `
                <div class="mol-cmp-card ${matched ? 'highlighted' : ''}">
                    <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;">
                        <strong style="color:${escHtml(m.moleculeColorHex)};">● ${escHtml(m.name)}</strong>
                        <span><strong>${escHtml(m.formula)}</strong> (${escHtml(m.molecularWeight)})</span>
                    </div>
                    <div style="font-size:0.72rem;color:var(--text-muted);margin-top:2px;">${escHtml(m.strength)} · ${escHtml(m.atomCount)} atoms, ${escHtml(m.bondCount)} bonds</div>
                    <div class="q-metrics-chips" style="margin-top:5px;">${elemSummary}</div>
                </div>
            `;
        }).join('');

        const tableRowsHtml = (cmp.comparisonRows || []).map(row => `
            <tr>
                <td><strong>${escHtml(row.field)}</strong></td>
                <td>${escHtml(row.a)}</td>
                <td>${escHtml(row.b)}</td>
            </tr>
        `).join('');

        out.innerHTML = `
            <div class="cmp-non-interchange">
                <strong>🛑 Non-Interchangeability &amp; Safety Notice:</strong> ${escHtml(cmp.interchangeabilityWarning)}
            </div>

            <div class="res-two-col">
                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:6px;"><span>💊</span> A: ${escHtml(pa.medicine)}</div>
                    <div style="font-size:0.77rem;color:var(--text-muted);margin-bottom:8px;">${escHtml(pa.brandName)} · ${escHtml(pa.safety.therapeuticClass)}</div>
                    ${renderMolSide(pa)}
                </div>
                <div class="card" style="padding:16px;">
                    <div class="card-title" style="margin-bottom:6px;"><span>💊</span> B: ${escHtml(pb.medicine)}</div>
                    <div style="font-size:0.77rem;color:var(--text-muted);margin-bottom:8px;">${escHtml(pb.brandName)} · ${escHtml(pb.safety.therapeuticClass)}</div>
                    ${renderMolSide(pb)}
                </div>
            </div>

            <div class="card" style="padding:16px;margin-bottom:16px;">
                <div class="card-title" style="margin-bottom:8px;"><span>✨</span> Animated Element &amp; Molecular Comparison</div>
                <div style="font-size:0.75rem;color:var(--text-muted);margin-bottom:8px;">Click any chemical element below to highlight active ingredients containing that element across both medicines:</div>
                <div style="display:flex;gap:7px;flex-wrap:wrap;margin-bottom:12px;">${elemChipsHtml}</div>
                <div class="chart-canvas-wrap">
                    <canvas id="cmp-visual-chart" width="760" height="230"></canvas>
                </div>
            </div>

            <div class="card" style="padding:16px;overflow-x:auto;">
                <div class="card-title" style="margin-bottom:10px;"><span>📊</span> Structured Pharmacological &amp; Safety Comparison Table</div>
                <table class="sg-comp-table">
                    <thead>
                        <tr>
                            <th style="width:22%;">Comparison Parameter</th>
                            <th style="width:39%;">${escHtml(pa.medicine)}</th>
                            <th style="width:39%;">${escHtml(pb.medicine)}</th>
                        </tr>
                    </thead>
                    <tbody>${tableRowsHtml}</tbody>
                </table>
            </div>
        `;

        drawComparisonChart(pa.medicine, ma, pb.medicine, mb);
    }

    function drawComparisonChart(nameA, ma, nameB, mb) {
        const canvas = document.getElementById('cmp-visual-chart');
        if (!canvas || !canvas.getContext) return;
        const ctx = canvas.getContext('2d');
        const W = canvas.width, H = canvas.height;
        ctx.clearRect(0, 0, W, H);
        ctx.fillStyle = '#0b1322';
        ctx.fillRect(0, 0, W, H);

        const metrics = [
            { label: 'Max Mol. Weight (g/mol)', a: ma.maxMolecularWeight, b: mb.maxMolecularWeight },
            { label: 'Verified Atoms', a: ma.totalVerifiedAtoms, b: mb.totalVerifiedAtoms },
            { label: 'Verified Bonds', a: ma.totalVerifiedBonds, b: mb.totalVerifiedBonds },
            { label: 'Mean TPSA (A²)', a: ma.meanTpsa, b: mb.meanTpsa },
        ];

        const padL = 42, padR = 20, padT = 32, padB = 34;
        const plotW = W - padL - padR, plotH = H - padT - padB;
        const grpW = plotW / metrics.length;
        const barW = Math.min(34, grpW * 0.28);

        ctx.fillStyle = '#0284c7'; ctx.fillRect(padL, 9, 12, 10);
        ctx.fillStyle = '#f8fafc'; ctx.font = '11px Poppins, Arial'; ctx.fillText(nameA, padL + 17, 18);
        ctx.fillStyle = '#14b8a6'; ctx.fillRect(padL + 185, 9, 12, 10);
        ctx.fillStyle = '#f8fafc'; ctx.fillText(nameB, padL + 202, 18);

        metrics.forEach((m, idx) => {
            const localMax = Math.max(1, m.a, m.b) * 1.15;
            const cx = padL + idx * grpW + grpW * 0.22;

            const hA = (m.a / localMax) * plotH;
            const hB = (m.b / localMax) * plotH;

            ctx.fillStyle = '#0284c7';
            ctx.fillRect(cx, padT + plotH - hA, barW, hA);
            ctx.fillStyle = '#bae6fd'; ctx.font = '10px Poppins, Arial';
            ctx.fillText(String(Math.round(m.a * 10) / 10), cx, padT + plotH - hA - 5);

            ctx.fillStyle = '#14b8a6';
            ctx.fillRect(cx + barW + 10, padT + plotH - hB, barW, hB);
            ctx.fillStyle = '#99f6e4';
            ctx.fillText(String(Math.round(m.b * 10) / 10), cx + barW + 10, padT + plotH - hB - 5);

            ctx.fillStyle = '#cbd5e1'; ctx.font = '10.5px Poppins, Arial';
            ctx.fillText(m.label, cx - 10, H - 10);
        });
    }

    // ── Bootstrapping on DOMContentLoaded ────────────────────────────────────
    function bootstrap() {
        try {
            const savedTheme = localStorage.getItem(LS_THEME_KEY) || 'light';
            applyTheme(savedTheme);
            const cb = document.getElementById('hist-consent-checkbox');
            if (cb) cb.checked = isThumbConsentGranted();
        } catch (_) {}
        renderHistoryList();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', bootstrap);
    } else {
        bootstrap();
    }
})();
