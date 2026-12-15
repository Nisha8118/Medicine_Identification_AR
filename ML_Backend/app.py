import os
import subprocess
import tempfile
import joblib
from flask import Flask, request, jsonify, send_from_directory, redirect
from flask_cors import CORS
from features import extract_features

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
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
CORS(app)

model = joblib.load(MODEL_PATH)

def send_3d_asset(directory, filename):
    low = filename.lower()
    if low.endswith(".usdz"):
        return send_from_directory(directory, filename, mimetype="model/vnd.usdz+zip")
    if low.endswith(".glb"):
        return send_from_directory(directory, filename, mimetype="model/gltf-binary")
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

# ── Prediction route (thread-safe temp upload cleanup) ───────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "Empty image filename"}), 400

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    _, ext = os.path.splitext(file.filename)
    ext = ext if ext.lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp") else ".jpg"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext, dir=UPLOAD_DIR) as tmp:
            tmp_path = tmp.name
        file.save(tmp_path)
        features = extract_features(tmp_path)
        features = features.reshape(1, -1)
        prediction = model.predict(features)
        return jsonify({"predicted_medicine": prediction[0]})
    except Exception as exc:
        return jsonify({"error": f"Failed to process image: {exc}"}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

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

@app.route("/open-blender")
def open_blender():
    view     = request.args.get("view", "tablet")   # ?view=tablet | strip | animation
    medicine = resolve_medicine_name(request.args.get("medicine", ""))

    if view == "animation":
        if medicine in ANIM_BLEND_FILENAMES:
            blend_file = os.path.join(ANIM_DIR, ANIM_BLEND_FILENAMES[medicine])
            label      = f"{medicine} (Animation)"
        else:
            blend_file = os.path.join(ANIM_DIR, ANIM_BLEND_FILENAMES["Acemiz"])
            label      = "Acemiz (Animation Showcase)"
    elif medicine in MEDICINE_KEYS:
        key        = MEDICINE_KEYS[medicine]
        suffix     = "strip" if view == "strip" else "tablet"
        blend_file = os.path.join(BLENDER_DIR, f"{key}_{suffix}.blend")
        label      = f"{medicine} ({suffix.title()})"
    elif view == "strip":
        blend_file = STRIP_BLEND
        label      = "Strip"
    else:
        blend_file = TABLET_BLEND
        label      = "Tablet"

    if not os.path.exists(blend_file):
        hint = "create_animations.py" if view == "animation" else "setup_blender_scenes.py"
        return jsonify({
            "error": f"{label} scene not found. Run {hint} first.",
            "path": blend_file
        }), 404

    if not os.path.exists(BLENDER_EXE):
        return jsonify({
            "error": "Desktop Blender launch is only available when running locally on Windows. Use the Download (.blend) button instead.",
            "cloudMode": True
        }), 501

    # Launch Blender in a NEW window (non-blocking)
    subprocess.Popen(
        [BLENDER_EXE, blend_file],
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )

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
    ("Manufacturing",        "Tablet Manufacturing Simulation",   "12.0s", "Frames 1–360 · Educational dosing, V-blending, die press, coating & blister flow"),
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
        "DigestionAbsorption", "MechanismOfAction", "MetabolismElimination",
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
                    "downloadUrl": f"/download-blend?medicine={med_name}&animation={anim_id}",
                })
        medicines_out.append({
            "name": med_name,
            "folder": folder,
            "short": short,
            "tabletPreview": f"/animations/{folder}/Previews/tablet_preview.png"
                if os.path.exists(os.path.join(GALLERY_ROOT, folder, "Previews", "tablet_preview.png")) else None,
            "stripPreview": f"/animations/{folder}/Previews/strip_preview.png"
                if os.path.exists(os.path.join(GALLERY_ROOT, folder, "Previews", "strip_preview.png")) else None,
            "completeProjectBlend": f"/download-blend?medicine={med_name}&animation=Complete_Project"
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

if __name__ == "__main__":
    import socket
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except OSError:
        local_ip = "127.0.0.1"
    print(f"\n  ✅ Server running!")
    print(f"  🖥️  On this PC:    http://127.0.0.1:{port}/app")
    print(f"  📱 On Phone/Tablet: http://{local_ip}:{port}/app")
    print(f"\n  Press Ctrl+C to stop.\n")
    app.run(debug=debug, host="0.0.0.0", port=port)
