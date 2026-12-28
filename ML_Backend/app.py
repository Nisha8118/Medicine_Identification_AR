import os
import gc
import glob
import shutil
import subprocess
import tempfile
import threading
import joblib
from flask import Flask, request, jsonify, send_from_directory, redirect, send_file
from flask_cors import CORS
from urllib.parse import quote
from features import extract_features
from ai_diagnostics import analyze_image_quality, evaluate_prediction_and_rejection, evaluate_tablet_prescan
from science_catalog import (
    load_medicine_full_profile, load_all_profiles, build_comparison_payload,
    build_drug_interaction_profile, check_pairwise_co_administration, build_knowledge_graph,
)
from pdf_report import generate_medicine_pdf_report
from cv_advanced import (
    visual_similarity_search, segment_tablet_and_defects, match_ocr_text_to_medicine,
    multi_image_predict, quality_intelligence_inspect, REF_SAMPLES_DIR,
)
from research_assistant import answer_research_question
import io

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "Frontend"))
UPLOAD_DIR   = os.path.join(BASE_DIR, "uploads")
MODEL_PATH   = os.path.join(BASE_DIR, "models", "medicine_svm.pkl")

BLENDER_EXE  = os.environ.get("BLENDER_EXE", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
BLENDER_DIR  = os.path.abspath(os.path.join(BASE_DIR, "..", "Blender_Models"))
ANIM_DIR     = os.path.join(BLENDER_DIR, "Animations")
GALLERY_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", "Animations"))
TABLET_BLEND = os.path.join(BLENDER_DIR, "tablet_scene.blend")
STRIP_BLEND  = os.path.join(BLENDER_DIR, "strip_scene.blend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='/static')
app.config["MAX_CONTENT_LENGTH"] = 24 * 1024 * 1024
CORS(app)

# Bound concurrent heavy image decodes/SKImage transforms to protect 512MB cloud RAM
_IMAGE_WORK_SEM = threading.Semaphore(2)


@app.errorhandler(413)
def handle_payload_too_large(_err):
    return jsonify({"error": "Uploaded image is too large (max 24 MB). Please crop or retry."}), 413

model = joblib.load(MODEL_PATH)

def send_3d_asset(directory, filename):
    low = filename.lower()
    if low.endswith(".usdz"):
        return send_from_directory(directory, filename, mimetype="model/vnd.usdz+zip", max_age=3600)
    if low.endswith(".glb"):
        return send_from_directory(directory, filename, mimetype="model/gltf-binary", max_age=3600)
    return send_from_directory(directory, filename)


# ── Serve frontend at /app ────────────────────────────────────────────────────
@app.route("/app")
def serve_frontend():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route("/app/<path:filename>")
def serve_frontend_file(filename):
    return send_3d_asset(FRONTEND_DIR, filename)

# ── Root redirect & cloud health check ────────────────────────────────────────
@app.route("/")
def home():
    return redirect("/app")

@app.route("/health")
def health():
    return jsonify({"status": "ok", "model_loaded": model is not None}), 200


@app.route("/favicon.ico")
def favicon():
    return ("", 204)

# ── Helpers for safe temp upload handling ─────────────────────────────────────
def _save_temp_upload(file_storage):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    _, ext = os.path.splitext(file_storage.filename)
    ext = ext if ext.lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp") else ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext, dir=UPLOAD_DIR) as tmp:
        tmp_path = tmp.name
    file_storage.save(tmp_path)
    return tmp_path


@app.route("/api/quality-check", methods=["POST"])
def quality_check():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Empty image filename"}), 400
    tmp_path = None
    try:
        tmp_path = _save_temp_upload(file)
        with _IMAGE_WORK_SEM:
            res = evaluate_tablet_prescan(model, tmp_path)
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": f"Failed to inspect image quality: {exc}"}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# ── Prediction route (thread-safe temp upload cleanup + AI diagnostics) ──────
@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Empty image filename"}), 400

    tmp_path = None
    try:
        tmp_path = _save_temp_upload(file)
        with _IMAGE_WORK_SEM:
            result = evaluate_prediction_and_rejection(model, tmp_path)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"error": f"Failed to process image: {exc}"}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        gc.collect()

# ── Open Blender with the predicted medicine scene (or 5-medicine showcase) ──
MEDICINE_KEYS = {
    "Acemiz":         "acemiz",
    "Meftal 250 DT":  "meftal",
    "Melecobalamine": "melecobalamine",
    "Montair":        "montair",
    "Zincovit":       "zincovit",
}

MEDICINE_ALIASES = {
    "acemiz": "Acemiz",
    "meftal_250_dt": "Meftal 250 DT",
    "meftal250dt": "Meftal 250 DT",
    "meftal": "Meftal 250 DT",
    "melecobalamine": "Melecobalamine",
    "mecobalamin": "Melecobalamine",
    "methylcobalamin": "Melecobalamine",
    "montair": "Montair",
    "montair_lc": "Montair",
    "montairlc": "Montair",
    "zincovit": "Zincovit",
}


def resolve_medicine_name(raw):
    if not raw:
        return ""
    s = str(raw).strip()
    if s in MEDICINE_KEYS:
        return s
    norm = s.lower().replace("-", "_").replace(" ", "_")
    while "__" in norm:
        norm = norm.replace("__", "_")
    if norm in MEDICINE_ALIASES:
        return MEDICINE_ALIASES[norm]
    compact = norm.replace("_", "")
    return MEDICINE_ALIASES.get(compact, s)

ANIM_BLEND_FILENAMES = {
    "Acemiz":         "Acemiz_Animation.blend",
    "Meftal 250 DT":  "Meftal_250_DT_Animation.blend",
    "Melecobalamine": "Melecobalamine_Animation.blend",
    "Montair":        "Montair_Animation.blend",
    "Zincovit":       "Zincovit_Animation.blend",
}

def _find_blender_executable():
    env_bin = os.environ.get("BLENDER_EXE")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    win_candidates = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"), reverse=True)
    for p in win_candidates:
        if os.path.exists(p):
            return p
    mac_bin = "/Applications/Blender.app/Contents/MacOS/Blender"
    if os.path.exists(mac_bin):
        return mac_bin
    return None


def _resolve_scene_blend_target(view, medicine):
    if view == "animation":
        if medicine in ANIM_BLEND_FILENAMES:
            return os.path.join(ANIM_DIR, ANIM_BLEND_FILENAMES[medicine]), f"{medicine} (Animation)"
        return os.path.join(ANIM_DIR, ANIM_BLEND_FILENAMES["Acemiz"]), "Acemiz (Animation Showcase)"
    if medicine in MEDICINE_KEYS:
        key = MEDICINE_KEYS[medicine]
        suffix = "strip" if view == "strip" else "tablet"
        return os.path.join(BLENDER_DIR, f"{key}_{suffix}.blend"), f"{medicine} ({suffix.title()})"
    if view == "strip":
        return STRIP_BLEND, "Strip"
    return TABLET_BLEND, "Tablet"


def _is_remote_client():
    if request.headers.get("X-Forwarded-For") or request.headers.get("CF-Connecting-IP"):
        return True
    addr = (request.remote_addr or "").strip()
    return addr not in ("127.0.0.1", "::1", "")


@app.route("/download-scene-blend")
def download_scene_blend():
    view = request.args.get("view", "tablet")
    medicine = resolve_medicine_name(request.args.get("medicine", ""))
    blend_file, _ = _resolve_scene_blend_target(view, medicine)
    if not os.path.exists(blend_file):
        # Fallback to Animations/<Folder>/Blender asset on cloud Docker builds where Blender_Models is excluded
        folder, short = GALLERY_FOLDERS.get(medicine, ("Acemiz", "Acemiz"))
        anim_id = "StripAssembly" if view == "strip" else ("TabletRotation" if view == "tablet" else "Journey")
        alt_dir = os.path.join(GALLERY_ROOT, folder, "Blender")
        alt_name, _ = resolve_gallery_filenames(folder, short, anim_id)
        alt_full = os.path.join(alt_dir, alt_name)
        if os.path.exists(alt_full):
            return send_from_directory(alt_dir, alt_name, as_attachment=True, download_name=alt_name)
        return jsonify({"error": f"Blender scene file not found ({os.path.basename(blend_file)})"}), 404
    return send_from_directory(
        os.path.dirname(blend_file),
        os.path.basename(blend_file),
        as_attachment=True,
        download_name=os.path.basename(blend_file),
    )


@app.route("/open-blender")
def open_blender():
    view     = request.args.get("view", "tablet")   # ?view=tablet | strip | animation
    medicine = resolve_medicine_name(request.args.get("medicine", ""))

    blend_file, label = _resolve_scene_blend_target(view, medicine)
    dl_url = f"/download-scene-blend?view={quote(view)}&medicine={quote(medicine or '')}"
    blender_exe = _find_blender_executable()

    # On cloud servers (Render) or when accessed from another laptop/phone, deliver downloadable .blend cleanly
    if _is_remote_client() or not blender_exe:
        return jsonify({
            "status": "cloud_download",
            "cloudMode": True,
            "filename": os.path.basename(blend_file),
            "downloadUrl": dl_url,
            "message": f"Downloading {os.path.basename(blend_file)} so you can open it in Blender on this computer.",
        }), 200

    if not os.path.exists(blend_file):
        hint = "create_animations.py" if view == "animation" else "setup_blender_scenes.py"
        return jsonify({
            "error": f"{label} scene not found. Run {hint} first.",
            "path": blend_file,
            "downloadUrl": dl_url,
        }), 404

    popen_kwargs = {}
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_CONSOLE

    subprocess.Popen([blender_exe, blend_file], **popen_kwargs)

    return jsonify({
        "status": "ok",
        "message": f"Blender opened with {label} scene",
        "file": blend_file
    })


# ── 3D Animation Gallery Assets & .blend Source File Downloads ───────────────
GALLERY_FOLDERS = {
    "Acemiz":         ("Acemiz",         "Acemiz"),
    "Meftal 250 DT":  ("Meftal_250_DT",  "Meftal"),
    "Melecobalamine": ("Melecobalamine", "Melecobalamine"),
    "Montair":        ("Montair",        "Montair"),
    "Zincovit":       ("Zincovit",       "Zincovit"),
}

GALLERY_ANIMATIONS = [
    ("Journey",              "Complete Journey: Tablet to Atoms", "20.0s", "Frames 1–600 · Seamless Tablet -> Macro -> Scan/Cutaway -> Microscopic -> Molecules -> Quantum Atom -> Return"),
    ("DigestionAbsorption",  "Digestion & Absorption in Body",    "15.0s", "Frames 1–450 · Oral Intake -> Stomach Disintegration/Dissolution -> Small Intestine Villi -> Bloodstream"),
    ("MechanismOfAction",    "Mechanism of Action (Target)",      "12.0s", "Frames 1–360 · Verified Active Molecule -> Biological Receptor/Enzyme -> Physiological Effect"),
    ("MetabolismElimination","Metabolism & Elimination",          "12.0s", "Frames 1–360 · Hepatic Biotransformation/Storage -> Renal Nephron vs. Biliary/Fecal Excretion"),
    ("CinematicReveal",      "Cinematic Tablet Reveal",           "10.0s", "Frames 1–300 · Moving studio spotlight, macro edges, DOF & 360° showcase"),
    ("XRay",                 "X-Ray Visualization",               "10.0s", "Frames 1–300 · Progressive laser beam scan, translucent internal view & restoration"),
    ("Composition",          "Composition Explorer",              "12.0s", "Frames 1–360 · Holographic scan, hexagonal active wafers, excipients & reassembly"),
    ("CrossSection",         "Advanced Cross-Section",            "12.0s", "Frames 1–360 · Macro reveal, virtual cutting plane, 3D cutaway & restoration"),
    ("DissolutionRelease",   "Tablet Dissolution & Drug Release",   "12.0s", "Frames 1–360 · Coat hydration/breakdown -> Particle disintegration -> API dispersion"),
    ("Manufacturing",        "9-Stage Pharmaceutical Manufacturing", "16.0s", "Frames 1–480 · Raw Prep -> Blending -> Granulation -> Press -> Coat/Polish -> QC -> Blister"),
    ("TabletRotation",       "Individual Tablet Rotation",        "3.0s",  "Frames 1–90 · 360° spin with front, edges & back inspection"),
    ("StripAssembly",        "Tablet-to-Strip Transformation",    "8.0s",  "Frames 1–240 · Tablets -> Plastic Blister Cavities -> Foil Backing Seal -> Front/Side/Back Reveal"),
    ("FrontToBack",          "Front-to-Back Rotation",            "4.0s",  "Frames 1–120 · 180° flip showcasing front & reverse foil print"),
    ("Cinematic",            "Cinematic Product Reveal",          "9.0s",  "Frames 1–270 · Studio lighting reveal, 3D typography & packaging"),
]


def resolve_gallery_filenames(folder, short, anim_id):
    if anim_id == "Complete_Project":
        return f"{folder}_Complete_Project.blend", f"{folder}_Journey.glb"
    if anim_id.endswith("_Molecule") and anim_id.replace("_", "").isalnum():
        return f"{anim_id}.blend", f"{anim_id}.glb"
    folder_ids = (
        "Journey", "Composition", "CinematicReveal", "XRay", "Manufacturing",
        "DigestionAbsorption", "MechanismOfAction", "MetabolismElimination", "DissolutionRelease",
    )
    prefix = folder if anim_id in folder_ids else short
    return f"{prefix}_{anim_id}.blend", f"{prefix}_{anim_id}.glb"


@app.route("/animations/<path:filename>")
def serve_animation_asset(filename):
    return send_3d_asset(GALLERY_ROOT, filename)


@app.route("/api/gallery-manifest")
def gallery_manifest():
    medicines_out = []
    for med_name, (folder, short) in GALLERY_FOLDERS.items():
        has_new_reveal = os.path.exists(os.path.join(GALLERY_ROOT, folder, "GLB", f"{folder}_CinematicReveal.glb"))
        anims_out = []
        for anim_id, title, duration, desc in GALLERY_ANIMATIONS:
            if anim_id == "Cinematic" and has_new_reveal:
                continue
            blend_name, glb_name = resolve_gallery_filenames(folder, short, anim_id)
            blend_rel = os.path.join(folder, "Blender", blend_name)
            glb_rel   = os.path.join(folder, "GLB",     glb_name)
            if os.path.exists(os.path.join(GALLERY_ROOT, blend_rel)) and os.path.exists(os.path.join(GALLERY_ROOT, glb_rel)):
                anims_out.append({
                    "id": anim_id,
                    "title": title,
                    "duration": duration,
                    "description": desc,
                    "glbUrl": f"/animations/{folder}/GLB/{glb_name}",
                    "blendFilename": blend_name,
                    "downloadUrl": f"/download-blend?medicine={quote(med_name)}&animation={quote(anim_id)}",
                })
        medicines_out.append({
            "name": med_name,
            "folder": folder,
            "short": short,
            "tabletPreview": f"/animations/{folder}/Previews/tablet_preview.png"
                if os.path.exists(os.path.join(GALLERY_ROOT, folder, "Previews", "tablet_preview.png")) else None,
            "stripPreview": f"/animations/{folder}/Previews/strip_preview.png"
                if os.path.exists(os.path.join(GALLERY_ROOT, folder, "Previews", "strip_preview.png")) else None,
            "completeProjectBlend": f"/download-blend?medicine={quote(med_name)}&animation=Complete_Project"
                if os.path.exists(os.path.join(GALLERY_ROOT, folder, "Blender", f"{folder}_Complete_Project.blend")) else None,
            "completeProjectFilename": f"{folder}_Complete_Project.blend",
            "animations": anims_out,
        })
    return jsonify({"medicines": medicines_out})


@app.route("/api/medicine-science/<medicine>")
def get_medicine_science(medicine):
    medicine = resolve_medicine_name(medicine)
    if medicine not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown medicine '{medicine}'"}), 404
    folder, short = GALLERY_FOLDERS[medicine]
    sci_path = os.path.join(GALLERY_ROOT, folder, "Data", f"{short.lower()}_science.json")
    if not os.path.exists(sci_path):
        return jsonify({"error": f"Science profile for '{medicine}' not found"}), 404
    import json
    with open(sci_path, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/api/science-all")
def get_all_science_profiles():
    return jsonify({"medicines": load_all_profiles()})


@app.route("/api/compare")
def compare_medicines_route():
    med_a = resolve_medicine_name(request.args.get("med_a") or request.args.get("a") or "Acemiz")
    med_b = resolve_medicine_name(request.args.get("med_b") or request.args.get("b") or "Montair")
    if med_a not in GALLERY_FOLDERS or med_b not in GALLERY_FOLDERS:
        return jsonify({"error": f"Invalid comparison pair '{med_a}' vs '{med_b}'"}), 400
    return jsonify(build_comparison_payload(med_a, med_b))


@app.route("/api/report/pdf", methods=["POST"])
def download_scientific_pdf_report():
    payload = request.get_json(silent=True) or {}
    raw_med = payload.get("medicine") or payload.get("predicted_medicine") or ""
    med = resolve_medicine_name(raw_med)
    if med not in GALLERY_FOLDERS:
        # Fallback if rejected unknown medicine tries to inspect closest medicine
        closest = resolve_medicine_name(payload.get("closest_medicine") or "")
        med = closest if closest in GALLERY_FOLDERS else ""
    if med not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown or unsupported medicine '{raw_med}' for report export."}), 400

    profile = load_medicine_full_profile(med)
    if not profile:
        return jsonify({"error": f"Could not load verified profile for '{med}'"}), 404

    ai_payload = payload.get("aiPayload") if isinstance(payload.get("aiPayload"), dict) else None
    uploaded_img = payload.get("uploadedImageDataUrl")
    pdf_bytes = generate_medicine_pdf_report(profile, ai_payload=ai_payload, uploaded_image_data_url=uploaded_img)
    slug = med.lower().replace(" ", "_")
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{slug}_scientific_report.pdf",
    )


@app.route("/api/molecules/<medicine>")
def get_molecular_data(medicine):
    medicine = resolve_medicine_name(medicine)
    if medicine not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown medicine '{medicine}'"}), 404
    folder, short = GALLERY_FOLDERS[medicine]
    data_path = os.path.join(GALLERY_ROOT, folder, "Data", f"{short.lower()}_molecules.json")
    if not os.path.exists(data_path):
        return jsonify({"medicine": medicine, "status": "pending_verification", "activeIngredients": []})
    import json
    with open(data_path, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/download-blend")
def download_blend():
    medicine  = resolve_medicine_name(request.args.get("medicine", ""))
    animation = request.args.get("animation", "CrossSection").strip()

    if medicine not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown medicine '{medicine}'"}), 400

    valid_ids = {item[0] for item in GALLERY_ANIMATIONS} | {"Complete_Project"}
    is_mol_file = animation.endswith("_Molecule") and animation.replace("_", "").isalnum()
    if animation not in valid_ids and not is_mol_file:
        return jsonify({"error": f"Unknown animation '{animation}'"}), 400

    folder, short = GALLERY_FOLDERS[medicine]
    blend_dir  = os.path.join(GALLERY_ROOT, folder, "Blender")
    blend_file, _ = resolve_gallery_filenames(folder, short, animation)
    full_path  = os.path.join(blend_dir, blend_file)

    if not os.path.exists(full_path):
        return jsonify({"error": f"Blender file {blend_file} not found"}), 404

    return send_from_directory(
        blend_dir,
        blend_file,
        as_attachment=True,
        download_name=blend_file,
    )


# ── Advanced Computer Vision Endpoints (Similarity, Segmentation, Defects, Multi-View, OCR) ─
@app.route("/api/cv/analyze", methods=["POST"])
def cv_analyze_image():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Empty image filename"}), 400
    tmp_path = None
    try:
        tmp_path = _save_temp_upload(file)
        with _IMAGE_WORK_SEM:
            sim = visual_similarity_search(model, tmp_path)
            seg = segment_tablet_and_defects(tmp_path)
        return jsonify({"similarity": sim, **seg})
    except Exception as exc:
        return jsonify({"error": f"CV analysis failed: {exc}"}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        gc.collect()


@app.route("/api/cv/ocr-match", methods=["POST"])
def cv_ocr_match():
    payload = request.get_json(silent=True) or {}
    return jsonify(match_ocr_text_to_medicine(payload.get("text", "")))


@app.route("/api/cv/predict-multi", methods=["POST"])
def cv_predict_multi():
    files = request.files.getlist("images")
    if not files:
        files = request.files.getlist("image")
    files = [f for f in files if f and f.filename]
    if not files:
        return jsonify({"error": "Upload at least 1 medicine image under 'images' field."}), 400
    tmp_items = []
    try:
        for f in files[:6]:
            tmp_items.append((_save_temp_upload(f), f.filename))
        with _IMAGE_WORK_SEM:
            res = multi_image_predict(model, tmp_items)
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": f"Multi-image prediction failed: {exc}"}), 400
    finally:
        for tp, _ in tmp_items:
            if tp and os.path.exists(tp):
                try:
                    os.remove(tp)
                except OSError:
                    pass
        gc.collect()


@app.route("/api/cv/ref-sample/<slug>")
def cv_ref_sample(slug):
    med = resolve_medicine_name(slug)
    if med not in GALLERY_FOLDERS:
        return jsonify({"error": "Unknown reference class"}), 404
    fname = f"{med.lower().replace(' ', '_')}.jpg"
    full = os.path.join(REF_SAMPLES_DIR, fname)
    if not os.path.exists(full):
        return jsonify({"error": "Reference sample thumbnail not found"}), 404
    return send_from_directory(REF_SAMPLES_DIR, fname, mimetype="image/jpeg")


@app.route("/api/virtual-lab")
def get_virtual_lab_manifest():
    glb_path = os.path.join(GALLERY_ROOT, "Virtual_Lab", "GLB", "Virtual_Pharm_Lab.glb")
    blend_path = os.path.join(GALLERY_ROOT, "Virtual_Lab", "Blender", "Virtual_Pharm_Lab.blend")
    stations = [
        {"id": "overview", "name": "Full Laboratory Floor", "cam": [0.0, 4.4, 10.5], "target": [0.0, 0.4, 0.0],
         "role": "Complete 6-station interactive pharmaceutical manufacturing, QC & microscopy suite."},
        {"id": "mixing", "name": "1. Powder Mixing (V-Blender)", "cam": [-5.0, 2.2, 5.2], "target": [-5.0, 0.85, 0.0],
         "role": "Tumbling stainless twin-shell V-blender homogenizing weighed API powders with core excipients."},
        {"id": "compression", "name": "2. Tablet Compression Press", "cam": [-3.0, 2.1, 4.8], "target": [-3.0, 0.75, 0.0],
         "role": "Multi-station rotary turret and cam punches compacting granules into precision cores (or bilayers)."},
        {"id": "coating", "name": "3. Coating Machine Pan", "cam": [-1.0, 2.1, 4.8], "target": [-1.0, 0.80, 0.0],
         "role": "Perforated rotating drum with dual atomizer nozzles for film-coated or sugar-coated tablets."},
        {"id": "blister", "name": "4. Blister Packaging Line", "cam": [1.0, 2.0, 4.8], "target": [1.0, 0.70, 0.0],
         "role": "Thermoforming PVC/Alu-Alu pockets, cavity loading, and heated metallic foil sealing station."},
        {"id": "qc", "name": "5. Optical Quality Inspection", "cam": [3.0, 2.0, 4.6], "target": [3.0, 0.75, 0.0],
         "role": "Automated conveyor vision dome scanning dimensions, coat integrity, and blister pocket fill."},
        {"id": "microscopy", "name": "6. Microscopic Examination", "cam": [5.0, 2.1, 4.4], "target": [5.0, 0.85, 0.0],
         "role": "Compound optical bench evaluating surface morphology, granular dispersion, and particle uniformity."},
    ]
    return jsonify({
        "available": os.path.exists(glb_path),
        "glbUrl": "/animations/Virtual_Lab/GLB/Virtual_Pharm_Lab.glb",
        "blendAvailable": os.path.exists(blend_path),
        "blendDownloadUrl": "/download-virtuallab-blend",
        "stations": stations,
    })


@app.route("/download-virtuallab-blend")
def download_virtuallab_blend():
    blend_dir = os.path.join(GALLERY_ROOT, "Virtual_Lab", "Blender")
    full = os.path.join(blend_dir, "Virtual_Pharm_Lab.blend")
    if not os.path.exists(full):
        return jsonify({"error": "Virtual_Pharm_Lab.blend not found"}), 404
    return send_from_directory(blend_dir, "Virtual_Pharm_Lab.blend", as_attachment=True, download_name="Virtual_Pharm_Lab.blend")


@app.route("/api/interactions/<medicine>")
def get_interactions_route(medicine):
    med = resolve_medicine_name(medicine)
    if med not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown medicine '{medicine}'"}), 404
    return jsonify(build_drug_interaction_profile(med))


@app.route("/api/interactions/pair")
def get_pair_interactions_route():
    med_a = resolve_medicine_name(request.args.get("med_a", "Acemiz"))
    med_b = resolve_medicine_name(request.args.get("med_b", "Meftal 250 DT"))
    if med_a not in GALLERY_FOLDERS or med_b not in GALLERY_FOLDERS:
        return jsonify({"error": f"Invalid medicine pair '{med_a}' vs '{med_b}'"}), 400
    return jsonify({"medA": med_a, "medB": med_b, **check_pairwise_co_administration(med_a, med_b)})


@app.route("/api/knowledge-graph/<medicine>")
def get_knowledge_graph_route(medicine):
    med = resolve_medicine_name(medicine)
    if med not in GALLERY_FOLDERS:
        return jsonify({"error": f"Unknown medicine '{medicine}'"}), 404
    return jsonify(build_knowledge_graph(med))


@app.route("/api/cv/quality-intelligence", methods=["POST"])
def cv_quality_intelligence():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Empty image filename"}), 400
    tmp_path = None
    try:
        tmp_path = _save_temp_upload(file)
        with _IMAGE_WORK_SEM:
            res = quality_intelligence_inspect(model, tmp_path)
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": f"Quality intelligence analysis failed: {exc}"}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        gc.collect()


@app.route("/api/assistant/ask", methods=["POST"])
def research_assistant_ask():
    payload = request.get_json(silent=True) or {}
    q = payload.get("question") or payload.get("query") or ""
    pref = resolve_medicine_name(payload.get("medicine", ""))
    st = str(payload.get("stage") or "").strip() or None
    return jsonify(answer_research_question(q, preferred_medicine=pref or None, stage=st))


@app.route("/api/digital-twin/all")
def digital_twin_all():
    """Unified Digital Twin metadata (tablet GLB, strip GLB, geometry, manufacturing, molecular, & scientific summary) for all 5 medicines."""
    profs = load_all_profiles()
    geom_specs = {
        "Acemiz":         {"slug": "acemiz",         "shape": "Oblong Sleek Film-Coated",   "lengthMm": 16.0, "widthMm": 6.6, "thickMm": 4.4, "tabsPerStrip": 10, "stripLayout": "2 x 5 PVC + Silver Foil"},
        "Meftal 250 DT":  {"slug": "meftal",         "shape": "Oblong Uncoated Dispersible", "lengthMm": 14.3, "widthMm": 7.5, "thickMm": 3.8, "tabsPerStrip": 10, "stripLayout": "4-2-4 PVC + Gold-Tint Foil"},
        "Melecobalamine": {"slug": "melecobalamine", "shape": "Soft-Oval Glossy Sugar-Coat", "lengthMm": 10.8, "widthMm": 9.3, "thickMm": 5.2, "tabsPerStrip": 15, "stripLayout": "3 x 5 Amber/Red PVC + Silver Foil"},
        "Montair":        {"slug": "montair",        "shape": "Round Biconvex Bilayer",      "lengthMm": 9.9,  "widthMm": 9.9, "thickMm": 4.2, "tabsPerStrip": 15, "stripLayout": "3 x 5 Opaque Silver Alu-Alu"},
        "Zincovit":       {"slug": "zincovit",       "shape": "Round Domed Glossy Glazed",   "lengthMm": 10.2, "widthMm": 10.2,"thickMm": 4.9, "tabsPerStrip": 15, "stripLayout": "3 x 5 Printed Silver Alu-Alu"},
    }
    twins = {}
    for med_name, prof in profs.items():
        gs = geom_specs[med_name]
        folder, short = GALLERY_FOLDERS[med_name]
        twins[med_name] = {
            **prof,
            "twinGeometry": gs,
            "models": {
                "tabletGlb": f"/app/models/{gs['slug']}_tablet.glb",
                "stripGlb": f"/app/models/{gs['slug']}_strip.glb",
                "manufacturingGlb": f"/animations/{folder}/GLB/{folder}_Manufacturing.glb",
                "dissolutionGlb": f"/animations/{folder}/GLB/{folder}_DissolutionRelease.glb",
                "journeyGlb": f"/animations/{folder}/GLB/{folder}_Journey.glb",
                "crossSectionGlb": f"/animations/{folder}/GLB/{short}_CrossSection.glb",
            },
        }
    return jsonify({"twins": twins, "note": "Estimated proportional tablet visualization ratios derived from project 3D geometry models; verify physical caliper measurements against manufacturer specs."})

def _ensure_dev_tls_cert(local_ip):
    """Generate a local self-signed TLS certificate via OpenSSL for HTTPS WebXR/AR LAN testing."""
    import shutil
    cert_dir = os.path.join(BASE_DIR, "certs")
    os.makedirs(cert_dir, exist_ok=True)
    cert_path = os.path.join(cert_dir, "dev_cert.pem")
    key_path = os.path.join(cert_dir, "dev_key.pem")
    if os.path.exists(cert_path) and os.path.exists(key_path):
        return cert_path, key_path
    openssl_bin = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
    if not os.path.exists(openssl_bin):
        raise RuntimeError(f"OpenSSL executable not found at {openssl_bin}")
    san = f"DNS:localhost,IP:127.0.0.1,IP:{local_ip}" if local_ip and local_ip != "127.0.0.1" else "DNS:localhost,IP:127.0.0.1"
    cfg_path = os.path.join(cert_dir, "dev_openssl.cnf")
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(
            "[req]\n"
            "distinguished_name = req_distinguished_name\n"
            "x509_extensions = v3_req\n"
            "prompt = no\n"
            "[req_distinguished_name]\n"
            "CN = localhost\n"
            "[v3_req]\n"
            "subjectAltName = " + san + "\n"
        )
    subprocess.run(
        [
            openssl_bin, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", key_path, "-out", cert_path, "-days", "365",
            "-config", cfg_path, "-extensions", "v3_req",
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return cert_path, key_path


if __name__ == "__main__":
    import socket
    import sys
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    use_https = ("--https" in sys.argv) or (os.environ.get("ENABLE_HTTPS", "0") == "1")
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except OSError:
        local_ip = "127.0.0.1"
    scheme = "https" if use_https else "http"
    ssl_ctx = None
    if use_https:
        ssl_ctx = _ensure_dev_tls_cert(local_ip)
    print(f"\n  ✅ Server running ({scheme.upper()})!")
    print(f"  🖥️  On this PC:        {scheme}://127.0.0.1:{port}/app")
    print(f"  📱 On Phone/VR Headset:{' ' if use_https else ''} {scheme}://{local_ip}:{port}/app")
    if use_https:
        print(f"  🥽 TLS Dev Cert:      {ssl_ctx[0]}")
    print(f"\n  Press Ctrl+C to stop.\n")
    app.run(debug=debug, host="0.0.0.0", port=port, ssl_context=ssl_ctx)
