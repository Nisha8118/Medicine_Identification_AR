"""
Verified Pharmaceutical Knowledge, Comparison & Research Dashboard Aggregator.
Loads directly from Animations/<Folder>/Data/*_science.json and *_molecules.json
and pairs each medicine with verified regulatory safety & clinical metadata.
"""

import json
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GALLERY_ROOT = os.path.join(ROOT_DIR, "Animations")

MEDICINE_FOLDERS = {
    "Acemiz": ("Acemiz", "acemiz"),
    "Meftal 250 DT": ("Meftal_250_DT", "meftal"),
    "Melecobalamine": ("Melecobalamine", "melecobalamine"),
    "Montair": ("Montair", "montair"),
    "Zincovit": ("Zincovit", "zincovit"),
}

# Verified formulation, therapeutic, safety, and precaution records matching package strips & references
SAFETY_CATALOG = {
    "Acemiz": {
        "therapeuticClass": "Analgesic & Anti-Inflammatory (NSAID Combination)",
        "tabletCountPerStrip": "10 Tablets (2 x 5 grid)",
        "stripType": "PVC / PVDC Clear Blister + Printed Silver Aluminium Foil",
        "prescribedFor": [
            "Osteoarthritis, rheumatoid arthritis, and ankylosing spondylitis",
            "Acute musculoskeletal pain, sprains, low back pain, and tendinitis",
            "Post-operative, trauma-related, and dental pain/fever",
        ],
        "patientGroup": "Adults (>= 18 years) under physician supervision. Not established for pediatric use.",
        "mustAvoid": [
            "Allergy to Aceclofenac, Paracetamol, Sunset Yellow FCF, or NSAIDs",
            "Asthma/urticaria/angioedema triggered by aspirin or NSAIDs",
            "Active peptic ulceration, GI bleeding, severe heart/liver/kidney failure, or 3rd trimester pregnancy",
        ],
        "consultDoctorFirst": [
            "First/second trimester pregnancy or breastfeeding",
            "History of acid reflux, ulcers, hypertension, diabetes, or mild-to-moderate hepatic/renal disease",
        ],
        "interactions": [
            "Alcohol: raises Paracetamol liver toxicity and Aceclofenac GI bleeding risk",
            "Duplicate Paracetamol products (do not exceed 4000 mg/day total Paracetamol)",
            "Anticoagulants (Warfarin), Aspirin, Corticosteroids, ACE inhibitors/ARBs, Diuretics, Lithium, Methotrexate",
        ],
        "commonSideEffects": [
            "Nausea, indigestion (dyspepsia), heartburn, stomach pain, diarrhea",
            "Dizziness, mild headache, mild skin rash",
        ],
        "excipientsSummary": "Sunset Yellow FCF & Titanium Dioxide IP film-coating; core binders listed as 'Excipients q.s.' on strip.",
        "absorptionSummary": "Aceclofenac ~100% oral bioavailability (Tmax 1.25-3 h, >99% albumin-bound); Paracetamol 70-90% bioavailability (10-25% protein bound).",
        "clinicalSupervision": "Schedule H Prescription Drug — take with or after food under medical supervision.",
    },
    "Meftal 250 DT": {
        "therapeuticClass": "Analgesic & Anti-Inflammatory (Anthranilic Acid NSAID)",
        "tabletCountPerStrip": "10 Tablets (4-2-4 custom strip grid)",
        "stripType": "Clear PVC Blister + Printed Gold-Tint Aluminium Foil",
        "prescribedFor": [
            "Primary dysmenorrhea (painful menstrual periods) and menorrhagia",
            "Dental pain, muscle/joint sprains, osteoarthritis, rheumatoid arthritis",
            "Mild-to-moderate pain and symptomatic fever reduction",
        ],
        "patientGroup": "Adults and specifically dosed pediatric/adolescent patients (disperse tablet in water immediately before oral use).",
        "mustAvoid": [
            "Allergy to Mefenamic Acid or Tartrazine dye",
            "Aspirin/NSAID-sensitive asthma, active peptic ulcer, inflammatory bowel disease",
            "Peri-operative CABG surgery pain, severe heart/liver/kidney failure, 3rd trimester pregnancy",
        ],
        "consultDoctorFirst": [
            "Earlier pregnancy or breastfeeding",
            "Hypertension, asthma, mild renal/hepatic dysfunction, or anemia; stop immediately if severe diarrhea develops",
        ],
        "interactions": [
            "Warfarin, Aspirin, SSRIs/SNRIs, Corticosteroids (GI bleeding risk)",
            "Concurrent NSAIDs (additive renal and GI toxicity)",
            "Diuretics, ACE inhibitors, Lithium, Methotrexate, Alcohol",
        ],
        "commonSideEffects": [
            "Stomach upset, nausea, heartburn, abdominal cramps",
            "Diarrhea or constipation, mild dizziness or drowsiness",
        ],
        "excipientsSummary": "Tartrazine colour, sweetened & flavoured dispersible uncoated base ('Excipients q.s.').",
        "absorptionSummary": "Pre-dispersed in water prior to intake; rapidly absorbed in small intestine (Tmax 2-4 h, >90% albumin-bound).",
        "clinicalSupervision": "Schedule H Prescription Drug — lowest effective dose for short duration (<= 7 days).",
    },
    "Melecobalamine": {
        "therapeuticClass": "Neurological Vitamin B12 Coenzyme Supplement",
        "tabletCountPerStrip": "15 Tablets (3 x 5 grid)",
        "stripType": "Amber/Red Photoprotective Blister + Silver Aluminium Foil (Red/Blue Ink)",
        "prescribedFor": [
            "Peripheral neuropathy, diabetic neuropathy (tingling/numbness)",
            "Vitamin B12 deficiency from malabsorption or dietary insufficiency",
            "Megaloblastic anemia related to cobalamin deficiency",
        ],
        "patientGroup": "Primarily adults and elderly patients; pediatric use only under physician evaluation.",
        "mustAvoid": [
            "Known hypersensitivity to Mecobalamin, Cobalt, or sugar-coat excipients",
        ],
        "consultDoctorFirst": [
            "Leber's hereditary optic neuropathy (risk of optic nerve atrophy)",
            "Pregnancy, breastfeeding, folate deficiency, or chronic mercury exposure",
        ],
        "interactions": [
            "Metformin & proton-pump inhibitors / H2 blockers (reduce intestinal B12 absorption)",
            "Chloramphenicol (may blunt hematologic response) & heavy alcohol",
        ],
        "commonSideEffects": [
            "Mild nausea, loss of appetite, mild diarrhea",
            "Occasional headache or mild skin rash",
        ],
        "excipientsSummary": "Titanium Dioxide IP + light-shielding deep-red sugar coating ('Excipients q.s.').",
        "absorptionSummary": "Active two-step chaperone uptake via gastric Haptocorrin -> Intrinsic Factor -> ileal Cubilin receptors; Transcobalamin II transport.",
        "clinicalSupervision": "Verify exact prescribed strength (500 mcg vs 1500 mcg) on physical strip.",
    },
    "Montair": {
        "therapeuticClass": "Respiratory Anti-Allergic (Leukotriene + H1 Antihistamine)",
        "tabletCountPerStrip": "15 Tablets (3 x 5 grid)",
        "stripType": "Cold-Formed Opaque Silver Alu-Alu Moisture-Barrier Strip",
        "prescribedFor": [
            "Seasonal and perennial allergic rhinitis (sneezing, nasal congestion, rhinorrhea)",
            "Allergic rhinitis co-existing with mild-to-moderate chronic asthma",
            "Chronic idiopathic urticaria (allergic hives & itching)",
        ],
        "patientGroup": "Adult/adolescent strength (>= 15 years); children require dedicated pediatric doses.",
        "mustAvoid": [
            "Hypersensitivity to Montelukast, Levocetirizine, Cetirizine, or Hydroxyzine",
            "Severe renal impairment (CrCl < 10 mL/min) or hemodialysis",
            "Acute asthma attack / bronchospasm (NOT a rescue inhaler)",
        ],
        "consultDoctorFirst": [
            "Pregnancy/breastfeeding, urinary retention / enlarged prostate, aspirin-sensitive asthma",
            "Monitor promptly for neuropsychiatric mood, sleep, or behavioural changes (Montelukast caution)",
        ],
        "interactions": [
            "Alcohol & CNS depressants (additive drowsiness with Levocetirizine)",
            "Phenobarbital, Phenytoin, Rifampicin (CYP inducers lowering Montelukast levels)",
            "Theophylline & Ritonavir (clinical monitoring advised)",
        ],
        "commonSideEffects": [
            "Drowsiness, fatigue, dry mouth",
            "Headache, mild sore throat, abdominal discomfort",
        ],
        "excipientsSummary": "Yellow & Red Oxide of Iron bilayer colourants; proprietary bilayer core binders not itemized on strip.",
        "absorptionSummary": "Levocetirizine ~100% oral bioavailability; Montelukast ~64% mean adult bioavailability via small intestine.",
        "clinicalSupervision": "Schedule H Prescription Drug — typically once daily in the evening; never use for acute asthma attacks.",
    },
    "Zincovit": {
        "therapeuticClass": "Nutraceutical Multivitamin, Multimineral & Antioxidant Supplement",
        "tabletCountPerStrip": "15 Tablets (3 x 5 grid)",
        "stripType": "Cold-Formed Silver Alu-Alu Moisture-Barrier Strip (Apex Branding)",
        "prescribedFor": [
            "Dietary vitamin and trace mineral deficiency replenishment",
            "Nutritional immune & antioxidant support during convalescence",
            "General dietary supplementation as advised by physician/dietitian",
        ],
        "patientGroup": "Adults and adolescents ('One tablet daily'); keep out of reach of children.",
        "mustAvoid": [
            "Allergy to Grape Seed Extract, Lactose, Ponceau 4R (INS 124), Parabens (INS 219), or vitamins/minerals",
            "Hypervitaminosis A or D, or untreated trace mineral storage / severe renal clearance disorders",
        ],
        "consultDoctorFirst": [
            "Pregnancy/breastfeeding (avoid stacking extra Vitamin A 1000 mcg with prenatal supplements)",
            "Patients with diabetes or lactose intolerance (contains sugar/lactose) or taking thyroid/blood-thinner medicines",
        ],
        "interactions": [
            "Tetracycline / Fluoroquinolone antibiotics & Levothyroxine (Zn/Mg/Cu/Mn chelate drug absorption — space doses apart)",
            "Anticoagulants/Antiplatelets (review Vitamin E + Grape Seed Extract co-use)",
        ],
        "commonSideEffects": [
            "Mild gastric upset if taken on an empty stomach",
            "Harmless bright-yellow urine discolouration from Vitamin B2 (Riboflavin)",
        ],
        "excipientsSummary": "Sugar, INS 553(iii)/462/901/903 glazes, Methacrylic copolymer, CAP, Lactose, Starch, INS 171/124/219 (verified on label).",
        "absorptionSummary": "Saturable carrier-mediated uptake (SVCT1/2 for Vit C, RFVT1-3 for B2, Zip4/ZnT1 for Zinc) in upper small intestine.",
        "clinicalSupervision": "FSSAI Nutraceutical ('NOT FOR MEDICINAL USE') — do not exceed 1 tablet/day.",
    },
}


def load_medicine_full_profile(med_name: str) -> dict | None:
    if med_name not in MEDICINE_FOLDERS:
        return None
    folder, short = MEDICINE_FOLDERS[med_name]
    sci_path = os.path.join(GALLERY_ROOT, folder, "Data", f"{short}_science.json")
    mol_path = os.path.join(GALLERY_ROOT, folder, "Data", f"{short}_molecules.json")

    with open(sci_path, "r", encoding="utf-8") as f:
        sci = json.load(f)
    with open(mol_path, "r", encoding="utf-8") as f:
        mol_full = json.load(f)

    # Compact molecule metadata (omit raw 3D coordinates when building summaries/comparison)
    molecules_summary = []
    for ing in mol_full.get("activeIngredients", []):
        mw_raw = str(ing.get("molecularWeight", ""))
        mw_num = None
        for tok in mw_raw.replace("g/mol", "").split():
            try:
                mw_num = float(tok)
                break
            except ValueError:
                continue
        molecules_summary.append({
            "id": ing.get("id"),
            "name": ing.get("name"),
            "shortLabel": ing.get("shortLabel") or ing.get("name"),
            "role": ing.get("role"),
            "strength": ing.get("strength"),
            "purpose": ing.get("purpose"),
            "cid": ing.get("cid"),
            "rcsbCompId": ing.get("rcsbCompId"),
            "formula": ing.get("formula"),
            "molecularWeight": ing.get("molecularWeight"),
            "molecularWeightNumeric": mw_num,
            "exactMass": ing.get("exactMass"),
            "tpsa": ing.get("tpsa"),
            "xlogp": ing.get("xlogp"),
            "iupacName": ing.get("iupacName"),
            "atomCount": ing.get("atomCount", 0),
            "bondCount": ing.get("bondCount", 0),
            "elements": ing.get("elements", []),
            "moleculeColorHex": ing.get("moleculeColorHex", "#38BDF8"),
            "moleculeColorName": ing.get("moleculeColorName", "Cyan"),
            "pubchemUrl": ing.get("pubchemUrl"),
            "dataSource": ing.get("dataSource"),
        })

    safety = SAFETY_CATALOG[med_name]
    return {
        "medicine": med_name,
        "folder": folder,
        "brandName": sci.get("brandName"),
        "genericName": sci.get("genericName"),
        "category": sci.get("category"),
        "therapeuticClass": safety["therapeuticClass"],
        "tabletAppearance": sci.get("tabletAppearance"),
        "tabletCountPerStrip": safety["tabletCountPerStrip"],
        "stripType": safety["stripType"],
        "dosageForm": sci.get("formulationScience", {}).get("dosageForm"),
        "disintegrationBehavior": sci.get("formulationScience", {}).get("disintegrationBehavior"),
        "formulationScience": sci.get("formulationScience", {}),
        "digestionStages": sci.get("digestionStages", []),
        "mechanismOfAction": sci.get("mechanismOfAction", {}),
        "metabolismElimination": sci.get("metabolismElimination", {}),
        "safetySummary": sci.get("safetySummary"),
        "safety": safety,
        "activeMolecules": molecules_summary,
        "unverifiedExcipientsNote": mol_full.get("unverifiedExcipientsNote"),
        "moleculeDisclaimer": mol_full.get("disclaimer"),
        "nonDiscreteIngredients": mol_full.get("nonDiscreteIngredients", []),
        "sources": sci.get("sources", []),
        "narrations": sci.get("narrations", {}),
    }


def load_all_profiles() -> dict:
    return {name: load_medicine_full_profile(name) for name in MEDICINE_FOLDERS}


def build_comparison_payload(med_a: str, med_b: str) -> dict:
    all_profs = load_all_profiles()
    if med_a not in all_profs or med_b not in all_profs:
        raise ValueError(f"Unsupported medicine pair: {med_a}, {med_b}")

    pa = all_profs[med_a]
    pb = all_profs[med_b]

    def _summarize_med_metrics(p):
        mols = p["activeMolecules"]
        mws = [m["molecularWeightNumeric"] for m in mols if m["molecularWeightNumeric"] is not None]
        atoms = sum(int(m.get("atomCount") or 0) for m in mols)
        bonds = sum(int(m.get("bondCount") or 0) for m in mols)
        tpsa_vals = [float(m["tpsa"]) for m in mols if m.get("tpsa") is not None]
        return {
            "activeMoleculeCount": len(mols),
            "maxMolecularWeight": round(max(mws), 2) if mws else 0.0,
            "meanMolecularWeight": round(sum(mws) / len(mws), 2) if mws else 0.0,
            "totalVerifiedAtoms": atoms,
            "totalVerifiedBonds": bonds,
            "meanTpsa": round(sum(tpsa_vals) / len(tpsa_vals), 1) if tpsa_vals else 0.0,
            "formulasText": " | ".join(f"{m['shortLabel']}: {m['formula']}" for m in mols) or "Multiple / Complex",
            "mwText": " | ".join(f"{m['shortLabel']}: {m['molecularWeight']}" for m in mols) or "See details",
            "quantitiesText": " | ".join(f"{m['shortLabel']}: {m['strength']}" for m in mols) or p["genericName"],
        }

    ma = _summarize_med_metrics(pa)
    mb = _summarize_med_metrics(pb)

    same_med = med_a == med_b
    same_class = pa["safety"]["therapeuticClass"] == pb["safety"]["therapeuticClass"]
    if same_med:
        interchange_notice = (
            f"Same medicine selected ({med_a}). Verify exact pack strength (e.g. Acemiz vs Acemiz PLUS) directly on the blister strip."
        )
    elif same_class:
        interchange_notice = (
            f"Both {med_a} and {med_b} belong to NSAID pain/inflammation therapy, yet they contain different active molecules, "
            "dosage forms, contraindications (e.g., Tartrazine/diarrhea caution vs Paracetamol hepatic limit), and are NOT interchangeable."
        )
    else:
        interchange_notice = (
            f"{med_a} ({pa['safety']['therapeuticClass']}) and {med_b} ({pb['safety']['therapeuticClass']}) treat "
            "completely different clinical conditions and have entirely distinct active mechanisms. NEVER substitute one for the other."
        )

    rows = [
        {"field": "Brand / Manufacturer Reference", "a": pa["brandName"], "b": pb["brandName"]},
        {"field": "Therapeutic Category", "a": pa["safety"]["therapeuticClass"], "b": pb["safety"]["therapeuticClass"]},
        {"field": "Active Ingredients & Quantities", "a": ma["quantitiesText"], "b": mb["quantitiesText"]},
        {"field": "Chemical Formulas", "a": ma["formulasText"], "b": mb["formulasText"]},
        {"field": "Molecular Weights", "a": ma["mwText"], "b": mb["mwText"]},
        {"field": "Formulation Type", "a": pa["dosageForm"], "b": pb["dosageForm"]},
        {"field": "Strip Layout & Packaging", "a": f"{pa['tabletCountPerStrip']} · {pa['stripType']}", "b": f"{pb['tabletCountPerStrip']} · {pb['stripType']}"},
        {"field": "Mechanism of Action", "a": f"{pa['mechanismOfAction'].get('title')}: {pa['mechanismOfAction'].get('biologicalEffect')}", "b": f"{pb['mechanismOfAction'].get('title')}: {pb['mechanismOfAction'].get('biologicalEffect')}"},
        {"field": "Absorption & Bioavailability", "a": pa["safety"]["absorptionSummary"], "b": pb["safety"]["absorptionSummary"]},
        {"field": "Hepatic Metabolism", "a": " ".join(pa["metabolismElimination"].get("liverPathways", [])), "b": " ".join(pb["metabolismElimination"].get("liverPathways", []))},
        {"field": "Elimination & Half-Life", "a": f"Renal: {pa['metabolismElimination']['elimination']['renalPct']} | Fecal: {pa['metabolismElimination']['elimination']['fecalPct']} | t1/2: {pa['metabolismElimination']['elimination']['halfLife']}", "b": f"Renal: {pb['metabolismElimination']['elimination']['renalPct']} | Fecal: {pb['metabolismElimination']['elimination']['fecalPct']} | t1/2: {pb['metabolismElimination']['elimination']['halfLife']}"},
        {"field": "Excipients & Coating", "a": pa["safety"]["excipientsSummary"], "b": pb["safety"]["excipientsSummary"]},
        {"field": "Key Contraindications & Precautions", "a": "; ".join(pa["safety"]["mustAvoid"]), "b": "; ".join(pb["safety"]["mustAvoid"])},
        {"field": "Common Side Effects", "a": "; ".join(pa["safety"]["commonSideEffects"]), "b": "; ".join(pb["safety"]["commonSideEffects"])},
    ]

    return {
        "medicineA": pa,
        "medicineB": pb,
        "metricsA": ma,
        "metricsB": mb,
        "sameMedicine": same_med,
        "sameTherapeuticClass": same_class,
        "interchangeabilityWarning": interchange_notice,
        "comparisonRows": rows,
    }


def build_drug_interaction_profile(med_name: str) -> dict | None:
    prof = load_medicine_full_profile(med_name)
    if not prof:
        return None
    safety = prof["safety"]
    moa = prof["mechanismOfAction"]
    mols = prof["activeMolecules"]

    interactions = []
    for raw in safety.get("interactions", []):
        low = raw.lower()
        sev = "High Caution" if any(k in low for k in ("strictly", "avoid", "bleeding", "toxicity", "4000 mg")) else "Monitor / Space Doses"
        title, _, detail = raw.partition(":")
        interactions.append({
            "substance": title.strip(),
            "detail": detail.strip() or raw,
            "severity": sev,
        })

    return {
        "medicine": med_name,
        "brandName": prof["brandName"],
        "therapeuticClass": prof["therapeuticClass"],
        "activeIngredients": [
            {
                "name": m["name"],
                "formula": m["formula"],
                "molecularWeight": m["molecularWeight"],
                "role": m["role"],
                "strength": m["strength"],
            }
            for m in mols
        ],
        "biologicalTargets": moa.get("targets", []),
        "molecularInteractionMechanism": moa.get("biologicalEffect"),
        "pharmacologicalSteps": moa.get("steps", []),
        "activeVsClinicalNote": moa.get("activeVsEffect"),
        "drugAndFoodInteractions": interactions,
        "mustAvoid": safety.get("mustAvoid", []),
        "warningSigns": safety.get("warningSigns", []),
        "sources": prof.get("sources", []),
        "disclaimer": (
            "Pharmacological targets and interaction entries come strictly from cited regulatory monographs and PubChem/NIH summaries. "
            "No computational molecular docking scores or patient-specific prescriptions are generated."
        ),
    }


def check_pairwise_co_administration(med_a: str, med_b: str) -> dict:
    pair = {med_a, med_b}
    if med_a == med_b:
        return {
            "severity": "Duplicate Drug Warning",
            "summary": f"Selecting {med_a} twice represents duplicate therapy — never double-dose an existing medication.",
        }
    if pair == {"Acemiz", "Meftal 250 DT"}:
        return {
            "severity": "High Risk — Duplicate NSAID Combination",
            "summary": (
                "Both Acemiz (Aceclofenac) and Meftal 250 DT (Mefenamic Acid) are Non-Steroidal Anti-Inflammatory Drugs (NSAIDs). "
                "Co-administering multiple NSAIDs is contraindicated due to additive gastrointestinal ulceration, GI bleeding, and renal injury risk."
            ),
        }
    if "Montair" in pair and ("Acemiz" in pair or "Meftal 250 DT" in pair):
        nsaid = "Acemiz" if "Acemiz" in pair else "Meftal 250 DT"
        return {
            "severity": "Clinical Precaution — Aspirin/NSAID-Sensitive Asthma",
            "summary": (
                f"Official Montelukast prescribing warnings note that Montair does NOT eliminate NSAID-triggered bronchospasm. "
                f"Patients with aspirin- or NSAID-sensitive asthma must still avoid {nsaid} unless cleared by a physician."
            ),
        }
    if "Zincovit" in pair:
        other = (pair - {"Zincovit"}).pop()
        return {
            "severity": "Low / Spacing Check",
            "summary": (
                f"Zincovit contains divalent minerals (Zinc, Magnesium) which chelate tetracyclines, fluoroquinolones, and levothyroxine. "
                f"No direct COX/B12 antagonism is listed against {other}, though taking mineral supplements alongside gastric-irritant NSAIDs with food helps tolerability; consult a pharmacist."
            ),
        }
    return {
        "severity": "Distinct Classes — Prescriber Review Advisable",
        "summary": (
            f"{med_a} and {med_b} act on distinct biological pathways without a listed duplicate-class conflict in reference summaries, "
            "yet all concomitant medicines must be reviewed by a licensed physician or pharmacist."
        ),
    }


def build_knowledge_graph(med_name: str) -> dict | None:
    prof = load_medicine_full_profile(med_name)
    if not prof:
        return None
    mols = prof["activeMolecules"]
    moa = prof["mechanismOfAction"]
    met = prof["metabolismElimination"]
    elim = met.get("elimination", {})

    ingredients_str = ", ".join(m["shortLabel"] for m in mols) or prof["genericName"]
    formulas_str = ", ".join(f"{m['shortLabel']}: {m['formula']}" for m in mols)
    mw_str = ", ".join(f"{m['molecularWeight']}" for m in mols)
    targets_str = "; ".join(moa.get("targets", []))

    nodes = [
        {
            "id": "medicine", "order": 1, "label": "Medicine", "value": prof["medicine"],
            "sub": prof["brandName"],
            "detail": f"{prof['medicine']} ({prof['brandName']}) — {prof['category']}. Dosage form: {prof['dosageForm']}.",
            "actionLabel": "Open Overview (Stage 1)", "actionType": "stage", "actionArg": "overview",
        },
        {
            "id": "ingredient", "order": 2, "label": "Ingredient", "value": ingredients_str,
            "sub": prof["dosageForm"],
            "detail": "Verified active pharmaceutical constituents: " + " | ".join(f"{m['name']} ({m['strength']})" for m in mols),
            "actionLabel": "Open Composition (Stage 2)", "actionType": "stage", "actionArg": "composition",
        },
        {
            "id": "formula", "order": 3, "label": "Formula", "value": formulas_str,
            "sub": mw_str,
            "detail": "Verified chemical compositions and molecular weights: " + " | ".join(f"{m['name']}: {m['formula']} ({m['molecularWeight']})" for m in mols),
            "actionLabel": "Animate Formulas (Stage 3)", "actionType": "stage", "actionArg": "formula",
        },
        {
            "id": "molecule", "order": 4, "label": "Molecule", "value": f"{len(mols)} Verified 3D Conformer(s)",
            "sub": "PubChem / RCSB PDB",
            "detail": "3D coordinates & covalent bonds verified for: " + " | ".join(f"{m['name']} ({m['atomCount']} atoms, {m['bondCount']} bonds)" for m in mols),
            "actionLabel": "Inspect 3D Molecules", "actionType": "molecule", "actionArg": prof["medicine"],
        },
        {
            "id": "target", "order": 5, "label": "Biological Target", "value": (moa.get("targets") or ["Physiological Pathway"])[0],
            "sub": "Receptor / Enzyme / Cofactor",
            "detail": f"Verified target(s): {targets_str}",
            "actionLabel": "Inspect Target Interaction", "actionType": "interactions", "actionArg": prof["medicine"],
        },
        {
            "id": "mechanism", "order": 6, "label": "Mechanism", "value": moa.get("title", "Mechanism of Action"),
            "sub": "Molecular Signaling",
            "detail": "Stepwise mechanism: " + " -> ".join(moa.get("steps", [])),
            "actionLabel": "Play Mechanism (Stage 7)", "actionType": "stage", "actionArg": "how_it_works",
        },
        {
            "id": "effect", "order": 7, "label": "Physiological Effect", "value": "Clinical Outcome",
            "sub": prof["safety"].get("therapeuticClass", ""),
            "detail": f"{moa.get('biologicalEffect', '')} ({moa.get('activeVsEffect', '')})",
            "actionLabel": "Watch Dissolution / Release", "actionType": "dissolution", "actionArg": prof["medicine"],
        },
        {
            "id": "metabolism", "order": 8, "label": "Metabolism", "value": "Hepatic / Cellular Pathways",
            "sub": "Biotransformation / Storage",
            "detail": " | ".join(met.get("liverPathways", [])),
            "actionLabel": "Play Metabolism (Stage 9)", "actionType": "stage", "actionArg": "metabolism",
        },
        {
            "id": "elimination", "order": 9, "label": "Elimination", "value": elim.get("halfLife", "Clearance"),
            "sub": "Renal & Biliary/Fecal",
            "detail": f"Renal: {elim.get('renalPct', 'N/A')} | Fecal/Bile: {elim.get('fecalPct', 'N/A')} | Half-life: {elim.get('halfLife', 'N/A')}",
            "actionLabel": "Download Research PDF", "actionType": "pdf", "actionArg": prof["medicine"],
        },
    ]
    edges = [
        {"from": nodes[i]["id"], "to": nodes[i + 1]["id"]}
        for i in range(len(nodes) - 1)
    ]
    return {"medicine": med_name, "nodes": nodes, "edges": edges, "sources": prof.get("sources", [])}

