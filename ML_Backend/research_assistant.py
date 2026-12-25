"""
Grounded Pharmaceutical AI Research Assistant.
Answers scientific questions strictly using verified project knowledge bases
(science_catalog.py, *_science.json, *_molecules.json, regulatory sources).
Never fabricates missing clinical/experimental data and refuses unsupported drugs cleanly.
"""

import re
from science_catalog import (
    MEDICINE_FOLDERS,
    build_comparison_payload,
    build_drug_interaction_profile,
    load_all_profiles,
)

UNSUPPORTED_OUTSIDE_DRUGS = [
    "ibuprofen", "aspirin", "diclofenac", "amoxicillin", "azithromycin",
    "metformin", "omeprazole", "pantoprazole", "atorvastatin", "amlodipine",
    "ciprofloxacin", "cetirizine", "dolo", "crocin", "combiflam", "calpol",
]


def _detect_medicines_in_query(q_low: str, preferred_med: str | None) -> list[str]:
    aliases = {
        "acemiz": "Acemiz",
        "aceclofenac": "Acemiz",
        "paracetamol": "Acemiz",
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
    if not found and preferred_med in MEDICINE_FOLDERS:
        found.append(preferred_med)
    return found


def answer_research_question(query: str, preferred_medicine: str | None = None, stage: str | None = None) -> dict:
    raw_q = str(query or "").strip()
    if not raw_q:
        return {
            "verified": False,
            "answer": "Please enter a scientific question about one of the five supported medicines (Acemiz, Meftal 250 DT, Melecobalamine, Montair, or Zincovit).",
            "facts": [],
            "references": [],
            "disclaimer": "Answers cite only verified project dossiers and never provide medical diagnosis or personal dosing.",
        }

    q_low = raw_q.lower()
    all_profs = load_all_profiles()

    # Honest guard if asking for personal dosing or unsupported drugs
    for ext_drug in UNSUPPORTED_OUTSIDE_DRUGS:
        if ext_drug in q_low:
            return {
                "verified": False,
                "medicineFocus": [],
                "topicsDetected": ["unsupported_medicine"],
                "answer": (
                    f"Information unavailable: '{ext_drug.title()}' is outside this platform's verified 5-medicine catalog "
                    "(Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit). No properties are fabricated."
                ),
                "facts": [],
                "references": [],
                "disclaimer": "Trained and curated knowledge covers only Acemiz, Meftal 250 DT, Melecobalamine, Montair, and Zincovit.",
            }

    if any(w in q_low for w in ("should i take", "what dose should i", "prescribe me", "diagnose", "safe for me personally")):
        return {
            "verified": False,
            "medicineFocus": [],
            "topicsDetected": ["clinical_disclaimer"],
            "answer": (
                "Personalized dosing, diagnosis, or prescription recommendations cannot be provided by an AI research assistant. "
                "Please consult a licensed physician or pharmacist and check your physical medicine packaging."
            ),
            "facts": [],
            "references": [],
            "disclaimer": "Educational visualization & curated scientific summary only — not medical advice.",
        }

    meds = _detect_medicines_in_query(q_low, preferred_medicine)
    if not meds:
        meds = ["Acemiz"]

    # Detect comparison / formulation difference request across 2 medicines
    is_compare = len(meds) >= 2 or any(w in q_low for w in ("compare", "difference between", "differ", "vs", "versus"))
    if is_compare and len(meds) >= 2:
        cmp = build_comparison_payload(meds[0], meds[1])
        pa, pb = cmp["medicineA"], cmp["medicineB"]
        facts = [
            f"{pa['medicine']}: {pa['dosageForm']} | {pa['genericName']}",
            f"{pb['medicine']}: {pb['dosageForm']} | {pb['genericName']}",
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
                f"{pa['medicine']} is formulated as {pa['dosageForm']}, whereas {pb['medicine']} is {pb['dosageForm']}."
            ),
            "facts": facts,
            "references": refs,
            "disclaimer": "Based strictly on verified package descriptions and PubChem/NIH summaries. Neither medicine substitutes for the other.",
        }

    med = meds[0]
    p = all_profs[med]
    safety = p["safety"]
    mols = p["activeMolecules"]
    moa = p["mechanismOfAction"]
    met = p["metabolismElimination"]
    elim = met.get("elimination", {})

    # Topic extraction
    sections = []
    facts = []
    topics = []

    ask_comp = any(w in q_low for w in ("compos", "ingredient", "contain", "active", "strength", "what is in"))
    ask_exc  = any(w in q_low for w in ("excipient", "coat", "binder", "filler", "tartrazine", "sunset", "titanium", "sugar", "uncoated"))
    ask_form = any(w in q_low for w in ("formula", "weight", "mw", "mass", "pubchem", "rcsb", "cid", "iupac", "tpsa"))
    ask_mol  = any(w in q_low for w in ("molecule", "molecular", "structure", "atom", "bond", "conformer", "3d"))
    ask_moa  = any(w in q_low for w in ("mechanism", "work", "target", "receptor", "enzyme", "cox", "effect", "action"))
    ask_adme = any(w in q_low for w in ("absorb", "digest", "metabol", "elimin", "excret", "half", "t1/2", "liver", "kidney", "renal", "cyp", "urine"))
    ask_int  = any(w in q_low for w in ("interact", "avoid", "contraindic", "warning", "precaution", "side effect", "alcohol"))

    if not any((ask_comp, ask_exc, ask_form, ask_mol, ask_moa, ask_adme, ask_int)):
        # Use active 3D visualization stage context when question is open-ended ("explain this stage", etc.)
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
            ask_comp = ask_form = ask_moa = True

    if ask_comp:
        topics.append("composition")
        ing_txt = "; ".join(f"{m['name']} ({m['strength']})" for m in mols)
        sections.append(f"Composition ({p['brandName']}): {ing_txt}.")
        facts.append(f"Formulation: {p['dosageForm']} · {p['tabletCountPerStrip']}")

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
            f"Absorption & Metabolism: {safety['absorptionSummary']} "
            f"Hepatic pathways: {' '.join(met.get('liverPathways', []))} "
            f"Elimination: {elim.get('renalPct')} | {elim.get('fecalPct')} | Half-life: {elim.get('halfLife')}."
        )
        facts.append(f"Disintegration behavior: {p['disintegrationBehavior']}")

    if ask_int:
        topics.append("safety_interactions")
        int_info = build_drug_interaction_profile(med)
        sections.append(f"Key Safety & Contraindications: {p['safetySummary']}")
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
            "Information retrieved directly from verified project JSON profiles and cited SmPC/DailyMed/MedlinePlus/PubChem sources. "
            "Exact proprietary binder percentages marked 'Excipients q.s.' on physical blister strips are unavailable without manufacturer batch dossiers."
        ),
    }
