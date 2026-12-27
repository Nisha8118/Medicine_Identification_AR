"""
Universal Pharmaceutical & Scientific AI Research Assistant.
Answers questions thoroughly using:
  1. Verified 5-medicine catalog (science_catalog.py, *_science.json, *_molecules.json)
  2. Platform architecture knowledge (SVM + HOG/RGB Classifier, Pre-Scan Gate, XAI, Blender 5.2, Three.js, AR/VR)
  3. Curated pharmacology, common medicines, & core chemistry/biology glossary
  4. Safe mathematical expression evaluator (AST-whitelisted arithmetic)
  5. Live public scientific & encyclopedic retrieval (PubChem PUG-REST + Wikipedia REST API)
Never blocks educational questions; appends calm clinical-safety guidance whenever personal dosing is asked.
"""

import ast
import json
import operator
import re
import urllib.parse
import urllib.request
from functools import lru_cache

from science_catalog import (
    MEDICINE_FOLDERS,
    build_comparison_payload,
    build_drug_interaction_profile,
    load_all_profiles,
)

USER_AGENT = "MedicineIdentificationAR-ResearchAssistant/2.0 (Educational Pharmaceutical Platform)"

COMMON_MEDICINES_KB = {
    "ibuprofen": {
        "name": "Ibuprofen",
        "class": "NSAID (Propionic Acid Derivative — Non-selective COX-1/COX-2 Inhibitor)",
        "formula": "C13H18O2",
        "mw": "206.28 g/mol",
        "cid": "3672",
        "uses": "Commonly used for mild-to-moderate pain, fever, headache, dental pain, menstrual cramps, and arthritis inflammation.",
        "moa": "Reversibly inhibits COX-1 and COX-2 enzymes, lowering prostaglandin synthesis involved in pain and inflammation.",
        "safety": "Take with food or milk to minimize gastric irritation; avoid in active stomach ulcers, severe renal impairment, NSAID-triggered asthma, or 3rd-trimester pregnancy.",
    },
    "aspirin": {
        "name": "Aspirin (Acetylsalicylic Acid)",
        "class": "Salicylate NSAID & Antiplatelet Agent",
        "formula": "C9H8O4",
        "mw": "180.16 g/mol",
        "cid": "2244",
        "uses": "Pain relief, fever, inflammatory conditions, and low-dose cardiovascular antiplatelet prophylaxis.",
        "moa": "Irreversibly acetylates and inhibits COX-1 and COX-2, blocking thromboxane A2 platelet aggregation and prostaglandin production.",
        "safety": "Avoid in children/adolescents recovering from viral infections (Reye syndrome risk), active bleeding/ulcers, or aspirin-sensitive asthma.",
    },
    "diclofenac": {
        "name": "Diclofenac",
        "class": "Phenylacetic Acid NSAID",
        "formula": "C14H11Cl2NO2",
        "mw": "296.15 g/mol",
        "cid": "3033",
        "uses": "Musculoskeletal pain, osteoarthritis, rheumatoid arthritis, sprains, and acute postoperative/dental inflammation.",
        "moa": "Potent COX-1/COX-2 inhibitor chemically related to Aceclofenac (Aceclofenac is the glycolic acid ester derivative of Diclofenac).",
        "safety": "Carries GI ulcer, renal, and cardiovascular NSAID risks; avoid in severe heart/kidney/liver failure or peptic ulcer disease.",
    },
    "naproxen": {
        "name": "Naproxen",
        "class": "Propionic Acid NSAID",
        "formula": "C14H14O3",
        "mw": "230.26 g/mol",
        "cid": "156391",
        "uses": "Longer-acting NSAID for arthritis, tendonitis, gout flares, dysmenorrhea, and musculoskeletal pain.",
        "moa": "Non-selective reversible inhibition of COX-1 and COX-2 enzymes.",
        "safety": "Avoid in active GI bleeding, severe kidney disease, or late pregnancy.",
    },
    "dolo": {
        "name": "Paracetamol / Acetaminophen (e.g., Dolo 650, Crocin, Calpol)",
        "class": "Analgesic & Antipyretic",
        "formula": "C8H9NO2",
        "mw": "151.16 g/mol",
        "cid": "1983",
        "uses": "Fever reduction (antipyretic) and mild-to-moderate pain (headache, body ache, post-vaccination fever). Also one of the two active ingredients in Acemiz (100 mg Aceclofenac + 325 mg Paracetamol).",
        "moa": "Central inhibition of prostaglandin synthesis in the CNS and modulation of descending serotonergic pain pathways.",
        "safety": "Do not exceed maximum daily Paracetamol limits across combined products; chronic alcohol or liver disease increases hepatotoxicity risk (NAPQI metabolite).",
    },
    "crocin": "dolo",
    "calpol": "dolo",
    "acetaminophen": "dolo",
    "combiflam": {
        "name": "Combiflam (Ibuprofen + Paracetamol)",
        "class": "Dual Analgesic / Antipyretic Combination (NSAID + Paracetamol)",
        "formula": "C13H18O2 + C8H9NO2",
        "mw": "206.28 + 151.16 g/mol",
        "cid": "3672",
        "uses": "Short-term relief of dental, musculoskeletal, joint pain, and fever.",
        "moa": "Combines peripheral anti-inflammatory COX inhibition (Ibuprofen) with central analgesia/antipyresis (Paracetamol).",
        "safety": "Avoid combining with other NSAIDs or Paracetamol products; respect gastric and hepatic safety limits.",
    },
    "amoxicillin": {
        "name": "Amoxicillin",
        "class": "Aminopenicillin Beta-Lactam Antibiotic",
        "formula": "C16H19N3O5S",
        "mw": "365.4 g/mol",
        "cid": "33613",
        "uses": "Bacterial infections (respiratory tract, ear, throat, urinary tract, and H. pylori regimens); NOT effective for viral colds or flu.",
        "moa": "Binds penicillin-binding proteins (PBPs) to inhibit bacterial cell-wall peptidoglycan cross-linking, causing cell lysis.",
        "safety": "Contraindicated in penicillin/beta-lactam allergy; always complete prescribed antibiotic courses as directed by a physician.",
    },
    "azithromycin": {
        "name": "Azithromycin",
        "class": "Macrolide Antibiotic",
        "formula": "C38H72N2O12",
        "mw": "749.0 g/mol",
        "cid": "447043",
        "uses": "Community bacterial respiratory, skin, ear, and specific sexually transmitted bacterial infections.",
        "moa": "Binds the 50S ribosomal subunit of susceptible bacteria to inhibit protein translocation and synthesis.",
        "safety": "Use only for bacterial infections under medical prescription; caution with QT-prolonging drugs and hepatic dysfunction.",
    },
    "ciprofloxacin": {
        "name": "Ciprofloxacin",
        "class": "Fluoroquinolone Antibiotic",
        "formula": "C17H18FN3O3",
        "mw": "331.34 g/mol",
        "cid": "2764",
        "uses": "Targeted bacterial infections (complicated UTIs, enteric/respiratory bacterial infections).",
        "moa": "Inhibits bacterial DNA gyrase and topoisomerase IV, blocking DNA replication.",
        "safety": "Chelated by multivalent cations like Zinc/Magnesium/Calcium (space apart from supplements such as Zincovit); FDA warns of rare tendon/nerve effects.",
    },
    "cetirizine": {
        "name": "Cetirizine",
        "class": "Second-Generation H1 Antihistamine",
        "formula": "C21H25ClN2O3",
        "mw": "388.9 g/mol",
        "cid": "2678",
        "uses": "Allergic rhinitis (sneezing, itchy/watery eyes) and urticaria. Levocetirizine (active R-enantiomer in Montair) provides higher H1 receptor affinity at half the weight dose.",
        "moa": "Selective inverse agonist/antagonist at peripheral histamine H1 receptors.",
        "safety": "Avoid alcohol/sedatives if drowsiness occurs; adjust in moderate-to-severe renal impairment.",
    },
    "metformin": {
        "name": "Metformin",
        "class": "Biguanide Antihyperglycemic (Type 2 Diabetes First-Line)",
        "formula": "C4H11N5",
        "mw": "129.16 g/mol",
        "cid": "4091",
        "uses": "Blood glucose management in Type 2 diabetes mellitus and PCOS.",
        "moa": "Decreases hepatic gluconeogenesis, reduces intestinal glucose absorption, and activates AMPK to improve peripheral insulin sensitivity.",
        "safety": "Long-term Metformin use can reduce intestinal Vitamin B12 absorption (clinical overlap with Mecobalamin supplementation); contraindicated in severe renal failure due to lactic acidosis risk.",
    },
    "omeprazole": {
        "name": "Omeprazole",
        "class": "Proton Pump Inhibitor (PPI)",
        "formula": "C17H19N3O3S",
        "mw": "345.4 g/mol",
        "cid": "4594",
        "uses": "GERD, heartburn, peptic ulcers, erosive esophagitis, and NSAID-associated gastric prophylaxis.",
        "moa": "Irreversibly blocks the gastric parietal cell H+/K+-ATPase proton pump after acid activation.",
        "safety": "Prolonged PPI suppression of gastric acid can impair dietary Vitamin B12, Magnesium, and Calcium absorption.",
    },
    "pantoprazole": {
        "name": "Pantoprazole",
        "class": "Proton Pump Inhibitor (PPI)",
        "formula": "C16H15F2N3O4S",
        "mw": "383.4 g/mol",
        "cid": "4679",
        "uses": "Acid reflux (GERD), erosive esophagitis, Zollinger-Ellison syndrome, and gastric ulcer protection alongside NSAIDs.",
        "moa": "Covalent inhibition of parietal cell H+/K+-ATPase enzyme.",
        "safety": "Long-term use may lower Vitamin B12 and serum magnesium.",
    },
    "atorvastatin": {
        "name": "Atorvastatin",
        "class": "HMG-CoA Reductase Inhibitor (Statin)",
        "formula": "C33H35FN2O5",
        "mw": "558.6 g/mol",
        "cid": "60823",
        "uses": "Lowers LDL cholesterol and triglycerides; reduces cardiovascular event risk.",
        "moa": "Competitively inhibits hepatic HMG-CoA reductase, upregulating LDL receptors on hepatocytes.",
        "safety": "Avoid in active liver disease or pregnancy; report unexplained muscle pain (myopathy) promptly.",
    },
    "amlodipine": {
        "name": "Amlodipine",
        "class": "Dihydropyridine Calcium Channel Blocker",
        "formula": "C20H25ClN2O5",
        "mw": "408.9 g/mol",
        "cid": "2162",
        "uses": "Hypertension (high blood pressure) and chronic stable/vasospastic angina.",
        "moa": "Inhibits L-type voltage-gated calcium influx into vascular smooth muscle and cardiac cells, causing arterial vasodilation.",
        "safety": "Can cause peripheral ankle edema, flushing, or dizziness; follow prescribed blood-pressure monitoring.",
    },
    "insulin": {
        "name": "Insulin",
        "class": "Peptide Hormone / Antidiabetic",
        "formula": "C257H383N65O77S6 (human chain ~5.8 kDa)",
        "mw": "5808 g/mol",
        "cid": "16129699",
        "uses": "Essential therapy for Type 1 diabetes and insulin-requiring Type 2 diabetes or diabetic ketoacidosis.",
        "moa": "Activates transmembrane insulin receptor tyrosine kinase, driving GLUT4 translocation and cellular glucose uptake.",
        "safety": "Primary acute risk is hypoglycemia; dosing must be strictly prescribed and monitored.",
    },
    "salbutamol": {
        "name": "Salbutamol (Albuterol)",
        "class": "Short-Acting Beta-2 Adrenergic Agonist (SABA Rescue Bronchodilator)",
        "formula": "C13H21NO3",
        "mw": "239.31 g/mol",
        "cid": "2083",
        "uses": "Rapid relief of acute bronchospasm/asthma attacks (unlike Montair/Montelukast, which is a chronic controller and NOT a rescue inhaler).",
        "moa": "Stimulates bronchial beta-2 adrenergic receptors -> elevates cAMP -> relaxes airway smooth muscle within minutes.",
        "safety": "Can cause fine tremor, mild tachycardia, or palpitations; over-reliance warrants physician asthma review.",
    },
}

CONCEPTS_KB = {
    "svm": (
        "Support Vector Machine (SVM) Classification in This Platform",
        "The medicine scanner extracts Histogram of Oriented Gradients (HOG) texture/edge descriptors and color-histogram RGB features from standardized tablet/strip photographs, then classifies them across the 5 trained classes (Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit) using a scikit-learn SVM model. Before running the scanning animation, a Pre-Scan Tablet Manifold Gate verifies image sharpness, lighting, non-UI pixel variance, and feature-space distance so unrelated photos are blocked cleanly.",
        ["HOG captures tablet contours, blister pocket grids, and embossing edges.", "RGB statistics capture coat/foil colors (e.g., Acemiz orange vs Meftal pale yellow vs Zincovit dark green vs Montair silver Alu-Alu).", "Out-of-distribution rejection blocks non-tablet images without leaking fake medicine names."],
    ),
    "alu-alu": (
        "Alu-Alu vs Clear PVC/PVDC Blister Packaging",
        "Clear PVC/PVDC blisters pair thermoformed transparent polymer cavities with a push-through silver or gold-tinted aluminum foil backing so tablets remain visible while protected (used for Acemiz, Meftal 250 DT, and light-filtering red PVC for Melecobalamine). Cold-formed Alu-Alu blisters sandwich the tablet between two opaque aluminum-laminate layers (used for Montair and Zincovit) to provide maximum barrier protection against moisture, oxygen, and UV light.",
        ["Montair & Zincovit use opaque cold-formed Alu-Alu 3x5 (15-tab) strips.", "Acemiz (2x5) and Meftal 250 DT (4-2-4 custom layout) use clear PVC blisters backed by printed foil.", "Melecobalamine uses photoprotective red/amber PVC with a horizontal silver accent stripe to shield light-sensitive Mecobalamin."],
    ),
    "cox": (
        "COX-1 and COX-2 Enzymes (NSAID Targets)",
        "Cyclooxygenase-1 (COX-1) and Cyclooxygenase-2 (COX-2) convert arachidonic acid into prostaglandins and thromboxanes. COX-1 is constitutively expressed in the stomach lining (protective mucus) and platelets, whereas COX-2 is strongly induced at sites of pain, fever, and inflammation. NSAIDs like Aceclofenac (Acemiz) and Mefenamic Acid (Meftal 250 DT) inhibit COX enzymes to relieve pain and inflammation, which also explains why prolonged NSAID exposure can irritate gastric mucosa.",
        ["Acemiz (Aceclofenac) preferentially inhibits COX-2 relative to COX-1.", "Meftal 250 DT (Mefenamic Acid) inhibits both COX-1 and COX-2 and blocks uterine prostaglandin synthesis in dysmenorrhea.", "Inhibition of protective COX-1 prostaglandins is why NSAIDs should be taken with food and avoided in active peptic ulcers."],
    ),
    "leukotriene": (
        "CysLT1 Leukotriene & Histamine H1 Dual Blockade",
        "During allergic rhinitis and airway inflammation, mast cells and eosinophils release both histamine (causing acute sneezing, itching, and runny nose via H1 receptors) and cysteinyl leukotrienes LTC4/LTD4/LTE4 (causing slower nasal congestion, mucosal edema, and bronchoconstriction via CysLT1 receptors). Dual formulations like Montair-LC combine Montelukast (CysLT1 antagonist) with Levocetirizine (selective H1 antagonist) to address both early and late inflammatory phases.",
        ["Levocetirizine targets rapid H1-mediated sneezing, itching, and rhinorrhea.", "Montelukast blocks CysLT1 receptors to reduce airway edema and congestion.", "Unlike rescue inhalers (Salbutamol), Montelukast is not for acute asthma attacks."],
    ),
    "bioavailability": (
        "Bioavailability, First-Pass Metabolism & Half-Life",
        "Oral bioavailability (F%) is the fraction of an administered dose that reaches systemic blood circulation unchanged after tablet disintegration, intestinal dissolution, gut-wall transit, and hepatic first-pass metabolism via portal vein CYP450 enzymes. Plasma elimination half-life (t1/2) is the time required for blood drug concentration to fall by 50%, determining dosing frequency (once daily vs twice daily).",
        ["Dispersible uncoated tablets (like Meftal 250 DT) bypass intact-tablet gastric disintegration by dispersing in water first.", "Film/sugar coats protect sensitive APIs from moisture, light (Melecobalamine), or bitter taste before hydrating in the GI tract.", "CYP2C9, CYP3A4, and UGT glucuronidation are major hepatic clearance enzymes for Acemiz, Meftal, and Montair."],
    ),
    "coating": (
        "Tablet Formulations: Film-Coated, Sugar-Coated, Bilayer & Dispersible",
        "Pharmaceutical tablets are engineered around drug stability and release kinetics: film-coated tablets (Acemiz) have a thin polymer shell for smooth swallowing and moisture protection; sugar-coated tablets (Melecobalamine, glazed Zincovit) form a thick glossy barrier against light and unpleasant odor/taste; bilayer tablets (Montair) compress two separate incompatible granulations into one two-tone tablet; uncoated dispersible tablets (Meftal 250 DT) contain superdisintegrants to break down into a uniform suspension in water before swallowing.",
        ["Schedule H means a prescription drug under India's Drugs and Cosmetics Rules.", "FSSAI marks regulated food/nutraceutical supplements like Zincovit ('NOT FOR MEDICINAL USE').", "'Excipients q.s.' stands for quantum sufficit — as much inactive binder/lubricant as needed per standard pharmacopoeial batch."],
    ),
    "blender": (
        "Blender 5.2 & WebGL/AR/VR 3D Visualization Pipeline",
        "All 5 medicines (Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit) are modeled individually in Blender 5.2 LTS with physically based Principled BSDF materials (clearcoat, metallic foil, transparent blister domes) and keyframed into .blend and .glb assets for Three.js AnimationMixer. The 4-Act Composition animation transitions from distinct CPK atomic spheres -> bonded 3D PubChem molecules -> excipients -> assembled tablet. Mobile WebXR hit-testing (Android) and USDZ Quick Look (iOS) power real-surface AR, while VR Lab provides an 8-zone navigable laboratory.",
        ["Cameras across all 83 Blender scenes use TRACK_TO target tracking and bounded frustum margins.", "Three.js computes keyframe Box3 envelopes dynamically for both desktop and mobile phone screens.", "PubChem PUG-REST coordinates provide verified atom positions and bond connectivity for active APIs."],
    ),
}


def _safe_http_json(url: str, timeout: float = 4.5):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def _safe_eval_math(expr_text: str):
    """Evaluate simple arithmetic safely using AST whitelist (supports +, -, *, /, **, %, parentheses)."""
    cleaned = expr_text.strip().rstrip("?").strip()
    m = re.match(r"^(?:calculate|compute|what\s+is|eval|solve)?\s*([0-9\.\+\-\*\/\(\)\s\^%]+)$", cleaned, re.I)
    if not m:
        return None
    raw_math = m.group(1).replace("^", "**").strip()
    if not any(op in raw_math for op in ("+", "-", "*", "/", "%")):
        return None
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def _eval_node(node):
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            right = _eval_node(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return ops[type(node.op)](_eval_node(node.left), right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](_eval_node(node.operand))
        raise ValueError("Unsupported expression")

    try:
        tree = ast.parse(raw_math, mode="eval")
        val = _eval_node(tree)
        if isinstance(val, float) and val.is_integer():
            val = int(val)
        elif isinstance(val, float):
            val = round(val, 6)
        return raw_math, val
    except Exception:
        return None


@lru_cache(maxsize=128)
def _lookup_pubchem_compound(term: str):
    if not term or len(term) > 70:
        return None
    try:
        q = urllib.parse.quote(term.strip())
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{q}/"
            "property/Title,MolecularFormula,MolecularWeight,IUPACName,TPSA/JSON"
        )
        data = _safe_http_json(url, timeout=4.2)
        props = (data.get("PropertyTable", {}).get("Properties") or [])
        if props:
            p = props[0]
            cid = p.get("CID")
            return {
                "cid": cid,
                "title": p.get("Title") or term.title(),
                "formula": p.get("MolecularFormula"),
                "mw": p.get("MolecularWeight"),
                "iupac": p.get("IUPACName"),
                "tpsa": p.get("TPSA"),
                "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}" if cid else "https://pubchem.ncbi.nlm.nih.gov/",
            }
    except Exception:
        return None
    return None


def _extract_wiki_search_term(raw_q: str) -> str:
    q = raw_q.strip().rstrip("?!.").strip()
    patterns = [
        r"^(?:what\s+(?:is|are|was|were)|who\s+(?:is|was|invented|discovered)|explain|define|tell\s+me\s+about|describe|how\s+does|how\s+do|why\s+(?:is|are|does|do)|meaning\s+of)\s+(?:a|an|the)?\s*(.+)$",
    ]
    for pat in patterns:
        m = re.match(pat, q, re.I)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return q


@lru_cache(maxsize=128)
def _lookup_wikipedia(query_str: str):
    term = _extract_wiki_search_term(query_str)
    if not term or len(term) < 2:
        return None
    try:
        search_url = (
            "https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&utf8=1&srlimit=3&srsearch="
            + urllib.parse.quote(term)
        )
        sdata = _safe_http_json(search_url, timeout=4.2)
        hits = (sdata.get("query", {}).get("search") or [])
        if not hits:
            return None
        title = hits[0].get("title")
        if not title:
            return None
        sum_url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_"))
        summary = _safe_http_json(sum_url, timeout=4.2)
        extract = (summary.get("extract") or "").strip()
        if not extract:
            return None
        page_url = (
            summary.get("content_urls", {}).get("desktop", {}).get("page")
            or f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
        )
        facts = []
        if summary.get("description"):
            facts.append(f"Topic Category: {summary['description']}")
        for h in hits[1:]:
            if h.get("title"):
                facts.append(f"Related Topic: {h['title']}")
        return {
            "title": summary.get("title") or title,
            "extract": extract,
            "facts": facts,
            "url": page_url,
        }
    except Exception:
        return None


def _detect_medicines_in_query(q_low: str) -> list[str]:
    aliases = {
        "acemiz": "Acemiz",
        "aceclofenac": "Acemiz",
        "meftal": "Meftal 250 DT",
        "mefenamic": "Meftal 250 DT",
        "melecobalamine": "Melecobalamine",
        "mecobalamin": "Melecobalamine",
        "methylcobalamin": "Melecobalamine",
        "methycobal": "Melecobalamine",
        "montair": "Montair",
        "montelukast": "Montair",
        "levocetirizine": "Montair",
        "zincovit": "Zincovit",
        "grape seed": "Zincovit",
    }
    found = []
    for k, med in aliases.items():
        if k in q_low and med not in found:
            found.append(med)
    # Only map standalone 'paracetamol' to Acemiz if another unrelated brand like dolo/crocin isn't asked
    if "paracetamol" in q_low and not any(b in q_low for b in ("dolo", "crocin", "calpol", "combiflam")):
        if "Acemiz" not in found:
            found.append("Acemiz")
    return found


def answer_research_question(query: str, preferred_medicine: str | None = None, stage: str | None = None) -> dict:
    raw_q = str(query or "").strip()
    if not raw_q:
        return {
            "verified": True,
            "medicineFocus": [],
            "topicsDetected": ["help"],
            "answer": "Please type any question — about the 5 scanned medicines (Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit), other drugs/chemicals, pharmacology, the SVM/3D/AR/VR platform, or general science.",
            "facts": [],
            "references": [],
            "disclaimer": "Educational and scientific information assistant; always consult a licensed clinician for personal medical decisions.",
        }

    q_low = raw_q.lower()
    all_profs = load_all_profiles()

    # 1. Greetings / Capabilities / Help
    if re.match(r"^(hi+|hello+|hey+|good\s+(?:morning|afternoon|evening)|namaste|help|who\s+are\s+you|what\s+can\s+you\s+do|thank(?:s|\s+you))\b", q_low):
        return {
            "verified": True,
            "medicineFocus": [preferred_medicine] if preferred_medicine in MEDICINE_FOLDERS else [],
            "topicsDetected": ["assistant_capabilities"],
            "answer": (
                "Hello! I am the AI Scientific & Pharmaceutical Assistant for this platform. You can ask me anything: "
                "detailed composition, dosage forms, blister packaging, mechanisms of action, digestion/ADME, drug interactions, "
                "and contraindications for Acemiz, Meftal 250 DT, Melecobalamine, Montair, and Zincovit — as well as questions "
                "about other common medicines, chemical formulas (PubChem), pharmacology concepts, how the SVM/3D/Blender/AR/VR platform works, "
                "calculations, or general science topics."
            ),
            "facts": [
                "5 Scanned Medicines: Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit.",
                "External Medicines & Chemistry: Verified via built-in pharmacology KB + live PubChem / Wikipedia.",
                "Platform & AI Help: Ask about SVM classification, pre-scan tablet gate, Blender 5.2 4-act composition, AR, or VR Lab.",
            ],
            "references": [],
            "disclaimer": "Educational scientific information only — consult a doctor or pharmacist for personal medical advice or dosing.",
        }

    # 2. Safe Arithmetic Calculation
    math_res = _safe_eval_math(raw_q)
    if math_res:
        expr_clean, ans_val = math_res
        return {
            "verified": True,
            "medicineFocus": [],
            "topicsDetected": ["calculation"],
            "answer": f"{expr_clean} = {ans_val}",
            "facts": [f"Evaluated safely: {expr_clean} -> {ans_val}"],
            "references": [],
            "disclaimer": "Arithmetic result computed safely via Python AST evaluator.",
        }

    personal_medical_note = None
    if any(w in q_low for w in ("should i take", "what dose should i", "can i take", "prescribe me", "diagnose", "safe for me personally", "my symptoms")):
        personal_medical_note = (
            "Clinical Safety Note: I cannot diagnose conditions or recommend personalized dosing for an individual; "
            "please consult a licensed physician or pharmacist and verify your physical medicine label. Below is the verified educational profile."
        )

    # 3. Overview of all 5 medicines / Symptom routing
    if any(p in q_low for p in ("which medicine", "supported medicine", "all five", "all 5", "list medicine", "what tablets can you scan", "what can this app identify")):
        facts = [
            f"{m}: {all_profs[m]['dosageForm']} | {all_profs[m]['safety']['therapeuticClass']}"
            for m in MEDICINE_FOLDERS
        ]
        return {
            "verified": True,
            "medicineFocus": list(MEDICINE_FOLDERS.keys()),
            "topicsDetected": ["catalog_overview"],
            "answer": (
                "The AI tablet scanner and 3D platform currently identify and visualize 5 medicines: "
                "Acemiz (Aceclofenac 100 mg + Paracetamol 325 mg, orange oblong film-coated), "
                "Meftal 250 DT (Mefenamic Acid 250 mg, pale-yellow dispersible 4-2-4 strip), "
                "Melecobalamine (Mecobalamin 500/1500 mcg, dark-maroon oval sugar-coated 3x5 strip), "
                "Montair (Montelukast 10 mg + Levocetirizine 5 mg, pink-peach/off-white bilayer 3x5 Alu-Alu strip), and "
                "Zincovit (Multivitamin + Multimineral + Grape Seed Extract, dark-green glazed 3x5 Alu-Alu strip)."
            ),
            "facts": facts,
            "references": [],
            "disclaimer": "Visual AI classification applies to these 5 trained classes; other medicines/photos are blocked by the Pre-Scan Tablet Gate.",
        }

    # 4. External Common Medicines KB (Dolo, Ibuprofen, Aspirin, Amoxicillin, Metformin, etc.)
    for ext_k, ext_entry in COMMON_MEDICINES_KB.items():
        if re.search(rf"\b{re.escape(ext_k)}\b", q_low):
            info = COMMON_MEDICINES_KB[ext_entry] if isinstance(ext_entry, str) else ext_entry
            pubchem = _lookup_pubchem_compound(info["name"].split("(")[0].strip())
            facts = [
                f"Drug Class: {info['class']}",
                f"Molecular Formula & Weight: {info['formula']} ({info['mw']})",
                f"Mechanism: {info['moa']}",
                f"Safety & Precautions: {info['safety']}",
            ]
            if pubchem and pubchem.get("iupac"):
                facts.append(f"IUPAC Name (PubChem CID {pubchem['cid']}): {pubchem['iupac']}")
            refs = [{"label": f"PubChem ({info['name'].split()[0]})", "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{info['cid']}"}]
            ans_parts = []
            if personal_medical_note:
                ans_parts.append(personal_medical_note)
            ans_parts.append(
                f"{info['name']} belongs to {info['class']}. General Uses: {info['uses']} "
                f"Mechanism: {info['moa']} Key Safety Note: {info['safety']} "
                f"(Note: Visual tablet-image scanning supports the 5 project medicines, while general pharmacology information is provided here for education.)"
            )
            return {
                "verified": True,
                "medicineFocus": [],
                "topicsDetected": ["external_medicine_pharmacology"],
                "answer": " ".join(ans_parts),
                "facts": facts,
                "references": refs,
                "disclaimer": "Educational pharmacology summary (PubChem-referenced); always follow a licensed clinician's prescription.",
            }

    # 5. Platform / AI / ML / Blender / AR / VR / Feature Explanations
    meds_named = _detect_medicines_in_query(q_low)
    platform_hits = []
    if any(w in q_low for w in ("svm", "hog", "classifier", "machine learning", "neural", "train", "accuracy", "non-tablet", "gate", "prescan", "pre-scan", "xai", "heatmap", "blur", "quality")):
        platform_hits.append(("svm", CONCEPTS_KB["svm"]))
    if any(w in q_low for w in ("blender", "3d model", "glb", "animation", "composition journey", "virtual lab", "vr lab", "webxr", "augmented reality", "ar mode", "voice narration")):
        platform_hits.append(("blender", CONCEPTS_KB["blender"]))
    if any(w in q_low for w in ("alu-alu", "alu alu", "blister", "pvc", "pvdc", "foil")):
        platform_hits.append(("alu-alu", CONCEPTS_KB["alu-alu"]))
    if any(w in q_low for w in ("cox-1", "cox-2", "cox1", "cox2", "cyclooxygenase")):
        platform_hits.append(("cox", CONCEPTS_KB["cox"]))
    if any(w in q_low for w in ("cyslt", "leukotriene")):
        platform_hits.append(("leukotriene", CONCEPTS_KB["leukotriene"]))
    if any(w in q_low for w in ("bioavailability", "first-pass", "first pass", "half-life", "half life")):
        platform_hits.append(("bioavailability", CONCEPTS_KB["bioavailability"]))
    if any(w in q_low for w in ("schedule h", "fssai", "q.s.", "film-coat", "sugar-coat", "dispersible", "bilayer")) and not meds_named:
        platform_hits.append(("coating", CONCEPTS_KB["coating"]))

    if platform_hits and not meds_named and not stage:
        title, body, f_list = platform_hits[0][1]
        return {
            "verified": True,
            "medicineFocus": [],
            "topicsDetected": [f"concept_{platform_hits[0][0]}"],
            "answer": f"{title}: {body}",
            "facts": f_list,
            "references": [],
            "disclaimer": "Explains implemented platform architecture and standard pharmaceutical science definitions.",
        }

    # 6. Check whether query targets our 5 project medicines (explicitly, via stage context, or medicine-attribute keywords)
    stage_or_deictic = bool(stage) or any(w in q_low for w in ("this tablet", "this medicine", "this strip", "this stage", "current tablet", "current medicine", "explain this", "selected medicine"))
    med_domain_kw = any(w in q_low for w in (
        "compos", "ingredient", "contain", "active", "strength", "excipient", "coat", "binder", "tartrazine",
        "sunset", "titanium", "sugar", "uncoated", "formula", "weight", "mw", "pubchem", "cid", "iupac", "tpsa",
        "molecule", "molecular", "structure", "atom", "bond", "mechanism", "work", "target", "receptor", "enzyme",
        "absorb", "digest", "metabol", "elimin", "excret", "liver", "kidney", "renal", "cyp", "urine",
        "interact", "avoid", "contraindic", "warning", "precaution", "side effect", "alcohol", "pregnant", "pregnancy",
        "breastfeed", "child", "pediatric", "elderly", "prescrib", "used for", "use of", "purpose", "strip", "color",
        "colour", "shape", "tablet count", "how many tablet", "pain", "fever", "allergy", "nerve", "vitamin"
    ))

    target_meds = meds_named[:]
    if not target_meds and preferred_medicine in MEDICINE_FOLDERS and (stage_or_deictic or med_domain_kw):
        target_meds = [preferred_medicine]
    elif not target_meds and stage_or_deictic:
        target_meds = ["Acemiz"]

    # Comparison mode across 2 medicines
    is_compare = len(target_meds) >= 2 or (any(w in q_low for w in ("compare", "difference between", "differ", "vs", "versus")) and len(target_meds) >= 1)
    if is_compare and len(target_meds) >= 2:
        cmp = build_comparison_payload(target_meds[0], target_meds[1])
        pa, pb = cmp["medicineA"], cmp["medicineB"]
        facts = [
            f"{pa['medicine']}: {pa['dosageForm']} ({pa['tabletCountPerStrip']}) | {pa['genericName']}",
            f"{pb['medicine']}: {pb['dosageForm']} ({pb['tabletCountPerStrip']}) | {pb['genericName']}",
            f"Absorption: {pa['medicine']} -> {pa['safety']['absorptionSummary']} || {pb['medicine']} -> {pb['safety']['absorptionSummary']}",
            f"Excipients/Coating: {pa['medicine']} -> {pa['safety']['excipientsSummary']} || {pb['medicine']} -> {pb['safety']['excipientsSummary']}",
        ]
        refs = (pa.get("sources") or []) + (pb.get("sources") or [])
        return {
            "verified": True,
            "medicineFocus": [pa["medicine"], pb["medicine"]],
            "topicsDetected": ["formulation_comparison"],
            "answer": (
                f"Comparison of {pa['medicine']} vs {pb['medicine']}: {cmp['interchangeabilityWarning']} "
                f"{pa['medicine']} is formulated as {pa['dosageForm']} ({pa['tabletCountPerStrip']}), whereas "
                f"{pb['medicine']} is {pb['dosageForm']} ({pb['tabletCountPerStrip']})."
            ),
            "facts": facts,
            "references": refs,
            "disclaimer": "Based on verified package descriptions and PubChem/NIH dossiers. Neither medicine substitutes for the other.",
        }

    # 7. Detailed 5-Medicine Answer Engine (Covers EVERY attribute cleanly)
    if target_meds:
        med = target_meds[0]
        p = all_profs[med]
        safety = p["safety"]
        mols = p["activeMolecules"]
        moa = p["mechanismOfAction"]
        met = p["metabolismElimination"]
        elim = met.get("elimination", {})

        sections = [personal_medical_note] if personal_medical_note else []
        facts = []
        topics = []

        ask_use  = (not stage and any(w in q_low for w in ("what is ", "about", "overview"))) or any(w in q_low for w in ("prescrib", "used for", "use of", "purpose", "treat", "benefit", "symptom", "pain", "fever", "allergy", "nerve", "vitamin"))
        ask_comp = any(w in q_low for w in ("compos", "ingredient", "contain", "active", "strength", "what is in"))
        ask_exc  = any(w in q_low for w in ("excipient", "coat", "binder", "filler", "tartrazine", "sunset", "titanium", "sugar", "uncoated"))
        ask_pack = any(w in q_low for w in ("strip", "pack", "blister", "foil", "count", "how many tablet", "color", "colour", "shape", "size", "look", "appear", "bilayer", "dispersible"))
        ask_form = any(w in q_low for w in ("formula", "weight", "mw", "mass", "pubchem", "rcsb", "cid", "iupac", "tpsa"))
        ask_mol  = any(w in q_low for w in ("molecule", "molecular", "structure", "atom", "bond", "element", "carbon", "hydrogen", "oxygen", "nitrogen", "chlorine", "cobalt", "fluorine", "conformer", "3d"))
        ask_moa  = any(w in q_low for w in ("mechanism", "work", "target", "receptor", "enzyme", "cox", "leukotriene", "effect", "action"))
        ask_adme = any(w in q_low for w in ("absorb", "digest", "metabol", "elimin", "excret", "half", "t1/2", "liver", "kidney", "renal", "cyp", "urine", "dissol", "disintegr"))
        ask_int  = any(w in q_low for w in ("interact", "avoid", "not take", "contraindic", "warning", "precaution", "side effect", "alcohol", "pregnant", "pregnancy", "breastfeed", "child", "elderly", "safe"))

        if not any((ask_use, ask_comp, ask_exc, ask_pack, ask_form, ask_mol, ask_moa, ask_adme, ask_int)):
            st = str(stage or "").lower()
            if st in ("composition", "cross_section"):
                ask_comp = ask_exc = True
            elif st in ("formula", "molecule", "atom"):
                ask_form = ask_mol = True
            elif st in ("how_it_works", "mechanism"):
                ask_moa = True
            elif st in ("digestion", "metabolism"):
                ask_adme = True
            else:
                ask_use = ask_comp = ask_moa = True

        if ask_use:
            topics.append("uses_indications")
            sections.append(
                f"{p['brandName']} ({p['genericName']}) — {safety['therapeuticClass']}: "
                f"Generally prescribed/used for {'; '.join(safety['prescribedFor'])}. Patient group: {safety['patientGroup']}"
            )

        if ask_comp:
            topics.append("composition")
            ing_txt = "; ".join(f"{m['name']} ({m['strength']})" for m in mols)
            sections.append(f"Active Composition: {ing_txt}.")
            facts.append(f"Formulation: {p['dosageForm']} · {p['tabletCountPerStrip']}")

        if ask_pack:
            topics.append("packaging_appearance")
            sections.append(
                f"Tablet & Blister Strip Design: {p['dosageForm']}, {safety['tabletCountPerStrip']} in {safety['stripType']}."
            )
            facts.append(f"Clinical classification / label note: {safety['clinicalSupervision']}")

        if ask_exc:
            topics.append("excipients")
            sections.append(f"Excipients & Coating: {safety['excipientsSummary']}")
            if p.get("unverifiedExcipientsNote"):
                facts.append(f"Verification Note: {p['unverifiedExcipientsNote']}")

        if ask_form or ask_mol:
            topics.append("formulas_molecules")
            f_lines = "; ".join(
                f"{m['shortLabel']}: {m['formula']} (MW {m['molecularWeight']}, {m['atomCount']} atoms, {m['bondCount']} bonds, TPSA {m.get('tpsa', 'N/A')} A^2)"
                for m in mols
            )
            sections.append(f"Verified Formulas & 3D Structures: {f_lines}.")
            for m in mols:
                el_txt = ", ".join(f"{e['symbol']}(Z={e['atomicNumber']})x{e['count']}" for e in m.get("elements", []))
                if el_txt:
                    facts.append(f"{m['shortLabel']} Elements: {el_txt} | PubChem CID {m.get('pubchemCid', 'N/A')}")
            if p.get("moleculeDisclaimer"):
                facts.append(p["moleculeDisclaimer"])

        if ask_moa:
            topics.append("mechanism")
            sections.append(f"Mechanism of Action ({moa.get('title')}): {moa.get('biologicalEffect')}")
            for t in moa.get("targets", []):
                facts.append(f"Target: {t}")

        if ask_adme:
            topics.append("adme")
            sections.append(
                f"Absorption, Metabolism & Elimination: {safety['absorptionSummary']} "
                f"Hepatic pathways: {' '.join(met.get('liverPathways', []))} "
                f"Elimination: {elim.get('renalPct')} | {elim.get('fecalPct')} | Half-life: {elim.get('halfLife')}."
            )
            facts.append(f"Disintegration behavior: {p['disintegrationBehavior']}")

        if ask_int:
            topics.append("safety_interactions")
            int_info = build_drug_interaction_profile(med)
            sections.append(
                f"Contraindications & Safety Precautions ({safety['clinicalSupervision']}): "
                f"Must Avoid: {'; '.join(safety['mustAvoid'])}. "
                f"Consult Doctor First (Pregnancy / Medical History): {'; '.join(safety['consultDoctorFirst'])}. "
                f"Common Side Effects: {'; '.join(safety['commonSideEffects'])}."
            )
            for item in int_info["drugAndFoodInteractions"][:4]:
                facts.append(f"[{item['severity']}] {item['substance']}: {item['detail']}")

        return {
            "verified": True,
            "medicineFocus": [med],
            "topicsDetected": topics,
            "answer": " ".join(sections),
            "facts": facts,
            "references": p.get("sources", []),
            "disclaimer": (
                "Retrieved from verified project JSON profiles and cited SmPC/DailyMed/MedlinePlus/PubChem sources. "
                "Educational reference only — consult a physician or pharmacist before starting or changing medication."
            ),
        }

    # 8. Open-Ended Universal Scientific / Chemical / General Knowledge Lookup (PubChem + Wikipedia)
    clean_topic = _extract_wiki_search_term(raw_q)
    pubchem_hit = _lookup_pubchem_compound(clean_topic) if len(clean_topic.split()) <= 4 else None
    wiki_hit = _lookup_wikipedia(raw_q)

    if wiki_hit or pubchem_hit:
        ans_parts = [personal_medical_note] if personal_medical_note else []
        facts = []
        refs = []
        topics = []
        if wiki_hit:
            topics.append("general_knowledge_wiki")
            ans_parts.append(wiki_hit["extract"])
            facts.extend(wiki_hit["facts"])
            refs.append({"label": f"Wikipedia: {wiki_hit['title']}", "url": wiki_hit["url"]})
        if pubchem_hit:
            topics.append("pubchem_lookup")
            pc_line = (
                f"PubChem Chemical Data — {pubchem_hit['title']} (CID {pubchem_hit['cid']}): "
                f"Formula {pubchem_hit['formula']}, Molecular Weight {pubchem_hit['mw']} g/mol."
            )
            if not wiki_hit:
                ans_parts.append(pc_line)
            facts.append(pc_line)
            if pubchem_hit.get("iupac"):
                facts.append(f"IUPAC Name: {pubchem_hit['iupac']}")
            refs.append({"label": f"PubChem CID {pubchem_hit['cid']}", "url": pubchem_hit["url"]})

        return {
            "verified": True,
            "medicineFocus": [],
            "topicsDetected": topics,
            "answer": " ".join(ans_parts),
            "facts": facts,
            "references": refs,
            "disclaimer": "Retrieved from live PubChem / Wikipedia scientific references for educational exploration.",
        }

    # 9. Smart Contextual Fallback (if offline or highly specialized query)
    return {
        "verified": False,
        "medicineFocus": [],
        "topicsDetected": ["general_guidance"],
        "answer": (
            f"Here is guidance on '{raw_q}': For any medicine question, I can explain active ingredients, mechanisms, "
            "absorption/metabolism, interactions, and blister packaging for Acemiz, Meftal 250 DT, Melecobalamine, Montair, "
            "and Zincovit, as well as common drugs (e.g., Ibuprofen, Paracetamol/Dolo, Aspirin, Amoxicillin, Metformin, Omeprazole) "
            "and general science topics. Could you add one keyword or phrase (such as a specific drug, symptom, concept, or compound name) "
            "so I can give a more targeted explanation?"
        ),
        "facts": [
            "Try asking about any active ingredient, disease/mechanism term (e.g., COX-2, neuropathy, asthma, hypertension), or platform feature.",
        ],
        "references": [],
        "disclaimer": "Live external lookup may be unavailable in offline sandbox environments; connected deployments query PubChem & Wikipedia automatically.",
    }
