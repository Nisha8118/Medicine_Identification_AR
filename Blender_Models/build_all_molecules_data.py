"""
Canonical verified molecular dataset generator for ALL FIVE medicines:
  1. Acemiz (Aceclofenac IP 100 mg + Paracetamol IP 325 mg)
  2. Meftal 250 DT (Mefenamic Acid IP 250 mg)
  3. Melecobalamine (Mecobalamin / Co-Methylcobalamin IP 500 mcg)
  4. Montair (Montelukast Sodium 10 mg eq. + Levocetirizine HCl 5 mg)
  5. Zincovit (Ascorbic Acid 80 mg, Niacinamide 18 mg, Riboflavin 2.5 mg + Grape Seed Extract / Minerals / Polymers)

Sources:
  - PubChem PUG-REST API (record_type=3d MMFF94 conformers, cached locally)
  - RCSB PDB Chemical Component Dictionary (COB_ideal.sdf + COB_meta.json for Co-Methylcobalamin)
  - Verified strip/composition specs in Frontend MEDICINE_SAFETY_DATA & ML_Backend/dataset
"""

import json
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = r"C:\Users\R N ARJUN\.gemini\antigravity\brain\55cae6d9-e7ba-4cbf-96f2-fda709b0950c\scratch"

ELEMENT_META = {
    1:  {"symbol": "H",  "name": "Hydrogen",   "cpkHex": "0xF8FAFC", "radius": 0.17},
    6:  {"symbol": "C",  "name": "Carbon",     "cpkHex": "0x334155", "radius": 0.28},
    7:  {"symbol": "N",  "name": "Nitrogen",   "cpkHex": "0x2563EB", "radius": 0.29},
    8:  {"symbol": "O",  "name": "Oxygen",     "cpkHex": "0xDC2626", "radius": 0.29},
    9:  {"symbol": "F",  "name": "Fluorine",   "cpkHex": "0x22C55E", "radius": 0.26},
    15: {"symbol": "P",  "name": "Phosphorus", "cpkHex": "0xF97316", "radius": 0.36},
    16: {"symbol": "S",  "name": "Sulfur",     "cpkHex": "0xEAB308", "radius": 0.36},
    17: {"symbol": "Cl", "name": "Chlorine",   "cpkHex": "0x16A34A", "radius": 0.34},
    27: {"symbol": "Co", "name": "Cobalt",     "cpkHex": "0xF472B6", "radius": 0.44},
}

SYMBOL_TO_Z = {v["symbol"].upper(): k for k, v in ELEMENT_META.items()}


def _center_atoms(atoms):
    if not atoms:
        return atoms
    n = len(atoms)
    cx = sum(a["x"] for a in atoms) / n
    cy = sum(a["y"] for a in atoms) / n
    cz = sum(a["z"] for a in atoms) / n
    for a in atoms:
        a["x"] = round(a["x"] - cx, 4)
        a["y"] = round(a["y"] - cy, 4)
        a["z"] = round(a["z"] - cz, 4)
    return atoms


def _build_element_summary(atoms):
    counts = {}
    for a in atoms:
        z = a["atomicNumber"]
        counts[z] = counts.get(z, 0) + 1
    out = []
    # Preferred order: C, H, N, O, Co, P, S, Cl, then others
    order = [6, 1, 7, 8, 27, 15, 16, 17, 9]
    ordered_zs = [z for z in order if z in counts] + sorted(z for z in counts if z not in order)
    for z in ordered_zs:
        m = ELEMENT_META[z]
        out.append({
            "symbol": m["symbol"],
            "name": m["name"],
            "atomicNumber": z,
            "count": counts[z],
            "cpkHex": m["cpkHex"],
        })
    return out


def _finalize_atoms_and_bonds(atoms, bonds):
    aid_to_idx = {a["aid"]: i for i, a in enumerate(atoms)}
    # Store raw coordinates before centering
    for i, a in enumerate(atoms):
        a["idx"] = i
        a["rawX"] = round(float(a["x"]), 4)
        a["rawY"] = round(float(a["y"]), 4)
        a["rawZ"] = round(float(a["z"]), 4)
        a["name"] = a.get("name") or a.get("elementName", a["symbol"])
        a["bondedTo"] = []
    _center_atoms(atoms)

    final_bonds = []
    for bi, b in enumerate(bonds):
        ia = aid_to_idx.get(b["aid1"])
        ib = aid_to_idx.get(b["aid2"])
        if ia is None or ib is None:
            continue
        od = int(b.get("order", 1))
        aa, ab = atoms[ia], atoms[ib]
        aa["bondedTo"].append(f"{ab['symbol']}#{ab['aid']} (order {od})")
        ab["bondedTo"].append(f"{aa['symbol']}#{aa['aid']} (order {od})")
        final_bonds.append({
            "idx": len(final_bonds),
            "a": ia,
            "b": ib,
            "aid1": int(b["aid1"]),
            "aid2": int(b["aid2"]),
            "order": od,
        })
    return atoms, final_bonds


def parse_pubchem_prefix(prefix, meta):
    d3 = json.load(open(os.path.join(SCRATCH, f"{prefix}_3d.json"), encoding="utf-8"))
    props_row = json.load(open(os.path.join(SCRATCH, f"{prefix}_props.json"), encoding="utf-8"))["PropertyTable"]["Properties"][0]
    iupac_row = json.load(open(os.path.join(SCRATCH, f"{prefix}_iupac.json"), encoding="utf-8"))["PropertyTable"]["Properties"][0]

    comp = d3["PC_Compounds"][0]
    elems = comp["atoms"]["element"]
    coords = comp["coords"][0]["conformers"][0]
    xs, ys, zs = coords["x"], coords["y"], coords["z"]

    atoms = []
    for i, z in enumerate(elems):
        em = ELEMENT_META[z]
        atoms.append({
            "aid": i + 1,
            "atomicNumber": z,
            "symbol": em["symbol"],
            "name": em["name"],
            "elementName": em["name"],
            "cpkHex": em["cpkHex"],
            "radius": em["radius"],
            "x": float(xs[i]),
            "y": float(ys[i]),
            "z": float(zs[i]),
        })

    bonds_d = comp.get("bonds", {})
    aid1s = bonds_d.get("aid1", [])
    aid2s = bonds_d.get("aid2", [])
    orders = bonds_d.get("order", [1] * len(aid1s))
    raw_bonds = [{"aid1": int(a1), "aid2": int(a2), "order": int(od)} for a1, a2, od in zip(aid1s, aid2s, orders)]
    atoms, bonds = _finalize_atoms_and_bonds(atoms, raw_bonds)

    urn_props = {}
    for p in comp.get("props", []):
        u = p.get("urn", {})
        label = u.get("label", "") + (":" + u.get("name", "") if u.get("name") else "")
        urn_props[label] = next(iter(p["value"].values()))

    smiles = urn_props.get("SMILES:Connectivity") or urn_props.get("SMILES:Canonical") or urn_props.get("SMILES:Isomeric") or ""
    inchikey = urn_props.get("InChIKey") or ""
    xlogp = urn_props.get("Log P:XLogP3")
    tpsa = props_row.get("TPSA") or urn_props.get("Topological:Polar Surface Area")

    return {
        "id": meta["id"],
        "name": meta["name"],
        "shortLabel": meta["shortLabel"],
        "role": meta["role"],
        "strength": meta["strength"],
        "purpose": meta["purpose"],
        "moleculeColorHex": meta["moleculeColorHex"],
        "moleculeColorName": meta["moleculeColorName"],
        "cid": props_row["CID"],
        "formula": props_row["MolecularFormula"],
        "molecularWeight": f"{props_row['MolecularWeight']} g/mol",
        "exactMass": f"{props_row.get('ExactMass', '')} Da" if props_row.get("ExactMass") else "",
        "xlogp": xlogp,
        "tpsa": tpsa,
        "iupacName": iupac_row.get("IUPACName", ""),
        "smiles": smiles,
        "inchikey": inchikey,
        "pubchemUrl": f"https://pubchem.ncbi.nlm.nih.gov/compound/{props_row['CID']}",
        "dataSource": "PubChem PUG-REST API (3D Conformer record_type=3d)",
        "blendFilename": f"{meta['blendStem']}.blend",
        "glbUrl": f"/animations/{meta['folder']}/GLB/{meta['blendStem']}.glb",
        "blendDownloadUrl": f"/download-blend?medicine={meta['medQuery']}&animation={meta['blendStem']}",
        "elements": _build_element_summary(atoms),
        "atomCount": len(atoms),
        "bondCount": len(bonds),
        "atoms": atoms,
        "bonds": bonds,
    }


def parse_rcsb_cob(meta):
    lines = open(os.path.join(SCRATCH, "COB_ideal.sdf"), encoding="utf-8").read().splitlines()
    cob_meta = json.load(open(os.path.join(SCRATCH, "COB_meta.json"), encoding="utf-8"))
    mec_props = json.load(open(os.path.join(SCRATCH, "mec_props.json"), encoding="utf-8"))["PropertyTable"]["Properties"][0]
    mec_iupac = json.load(open(os.path.join(SCRATCH, "mec_iupac.json"), encoding="utf-8"))["PropertyTable"]["Properties"][0]

    counts = lines[3]
    na = int(counts[:3])
    nb = int(counts[3:6])

    atoms = []
    for idx, line in enumerate(lines[4:4 + na]):
        # V2000 SDF fixed/whitespace format: x y z sym ...
        x = float(line[0:10].strip())
        y = float(line[10:20].strip())
        z = float(line[20:30].strip())
        sym = line[31:34].strip().upper()
        elem_z = SYMBOL_TO_Z[sym]
        em = ELEMENT_META[elem_z]
        atoms.append({
            "aid": idx + 1,
            "atomicNumber": elem_z,
            "symbol": em["symbol"],
            "name": em["name"],
            "elementName": em["name"],
            "cpkHex": em["cpkHex"],
            "radius": em["radius"],
            "x": x,
            "y": y,
            "z": z,
        })

    raw_bonds = []
    for line in lines[4 + na:4 + na + nb]:
        a1 = int(line[0:3].strip())
        a2 = int(line[3:6].strip())
        btype = int(line[6:9].strip())
        raw_bonds.append({"aid1": a1, "aid2": a2, "order": min(btype, 3)})
    atoms, bonds = _finalize_atoms_and_bonds(atoms, raw_bonds)

    desc = cob_meta.get("rcsb_chem_comp_descriptor", {})
    cc = cob_meta.get("chem_comp", {})

    return {
        "id": meta["id"],
        "name": meta["name"],
        "shortLabel": meta["shortLabel"],
        "role": meta["role"],
        "strength": meta["strength"],
        "purpose": meta["purpose"],
        "moleculeColorHex": meta["moleculeColorHex"],
        "moleculeColorName": meta["moleculeColorName"],
        "cid": mec_props["CID"],
        "rcsbCompId": "COB",
        "formula": "C63H92CoN13O14P",
        "molecularWeight": f"{cc.get('formula_weight', 1345.39)} g/mol (RCSB COB; {mec_props['MolecularWeight']} g/mol neutral CID {mec_props['CID']})",
        "exactMass": f"{mec_props.get('ExactMass', '')} Da",
        "xlogp": None,
        "tpsa": mec_props.get("TPSA"),
        "iupacName": mec_iupac.get("IUPACName", ""),
        "smiles": desc.get("SMILES_stereo") or desc.get("SMILES") or "",
        "inchikey": desc.get("InChIKey") or "",
        "pubchemUrl": f"https://www.rcsb.org/ligand/COB",
        "pubchemAltUrl": f"https://pubchem.ncbi.nlm.nih.gov/compound/{mec_props['CID']}",
        "dataSource": "RCSB PDB Chemical Component Dictionary (COB_ideal.sdf, 3D idealized coordinates) & PubChem CID 10898559",
        "blendFilename": f"{meta['blendStem']}.blend",
        "glbUrl": f"/animations/{meta['folder']}/GLB/{meta['blendStem']}.glb",
        "blendDownloadUrl": f"/download-blend?medicine={meta['medQuery']}&animation={meta['blendStem']}",
        "elements": _build_element_summary(atoms),
        "atomCount": len(atoms),
        "bondCount": len(bonds),
        "atoms": atoms,
        "bonds": bonds,
    }


def save_json(folder, filename, payload):
    data_dir = os.path.join(PROJECT_ROOT, "Animations", folder, "Data")
    os.makedirs(data_dir, exist_ok=True)
    out_path = os.path.join(data_dir, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB, {len(payload['activeIngredients'])} active molecules)")
    return out_path


def main():
    # 1. Acemiz: preserve existing PubChem 3D atom/bond coordinates, enrich with Molecule Legend colors & complex components
    acemiz_path = os.path.join(PROJECT_ROOT, "Animations", "Acemiz", "Data", "acemiz_molecules.json")
    acemiz_data = json.load(open(acemiz_path, encoding="utf-8"))
    acemiz_colors = {
        "aceclofenac": ("Aceclofenac", "#06B6D4", "Electric Cyan"),
        "paracetamol": ("Paracetamol", "#A855F7", "Violet Purple"),
    }
    for ing in acemiz_data["activeIngredients"]:
        sl, hx, nm = acemiz_colors[ing["id"]]
        ing["shortLabel"] = sl
        ing["moleculeColorHex"] = hx
        ing["moleculeColorName"] = nm
        ing["dataSource"] = "PubChem PUG-REST API (3D Conformer record_type=3d)"
    acemiz_data["disclaimer"] = (
        "Molecular structures show verified 3D conformers from PubChem rather than actual physical molecular packing inside a manufactured tablet."
    )
    acemiz_data["complexOrPolymerIngredients"] = [
        {"name": "Excipients q.s.", "category": "Tablet Matrix & Film-Coat Polymers", "note": "Specific proprietary binder/film polymer grades are not disclosed as discrete single molecules on the Acemiz PLUS strip."},
        {"name": "Sunset Yellow FCF & Titanium Dioxide IP", "category": "Approved Film-Coat Colorants", "note": "TiO2 is an extended inorganic crystal lattice rather than a discrete isolated molecule."},
    ]
    save_json("Acemiz", "acemiz_molecules.json", acemiz_data)

    # 2. Meftal 250 DT
    meftal_mol = parse_pubchem_prefix("mef", {
        "id": "mefenamic_acid",
        "name": "Mefenamic Acid IP",
        "shortLabel": "Mefenamic Acid",
        "role": "Active Pharmaceutical Ingredient (NSAID · Anthranilic Acid Derivative)",
        "strength": "250 mg per Meftal-250 DT uncoated dispersible tablet",
        "purpose": "Inhibits COX-mediated prostaglandin synthesis to relieve mild-to-moderate pain, fever, and dysmenorrhea.",
        "moleculeColorHex": "#F59E0B",
        "moleculeColorName": "Warm Amber",
        "blendStem": "Mefenamic_Acid_Molecule",
        "folder": "Meftal_250_DT",
        "medQuery": "Meftal+250+DT",
    })
    meftal_data = {
        "medicine": "Meftal 250 DT",
        "verifiedBrandNote": "Verified from Blue Cross Laboratories Meftal®-250 DT blister strip: Mefenamic Acid IP 250 mg uncoated dispersible tablet (Colour: Tartrazine, Excipients q.s.).",
        "source": "PubChem PUG-REST API (record_type=3d)",
        "unverifiedExcipientsNote": "Sweetened & flavoured dispersible base ('Excipients q.s.') and Tartrazine dye are non-API formulation constituents not fabricated as proprietary polymers.",
        "disclaimer": "Molecular structure shows verified 3D MMFF94 conformer geometry of Mefenamic Acid (PubChem CID 4044), not physical molecular packing in the tablet.",
        "activeIngredients": [meftal_mol],
        "complexOrPolymerIngredients": [
            {"name": "Dispersible Excipients q.s. (Sweetened & Flavoured)", "category": "Disintegrant & Dispersible Base", "note": "Formulated to disintegrate rapidly in water; proprietary base polymers are not disclosed individually on packaging."},
            {"name": "Tartrazine (FD&C Yellow #5)", "category": "Pharmaceutical Colorant", "note": "Pale-yellow synthetic azo dye giving the tablet and foil accent their characteristic yellow appearance."},
        ],
    }
    save_json("Meftal_250_DT", "meftal_molecules.json", meftal_data)

    # 3. Melecobalamine
    meco_mol = parse_rcsb_cob({
        "id": "mecobalamin",
        "name": "Mecobalamin IP (Methylcobalamin)",
        "shortLabel": "Mecobalamin (B12)",
        "role": "Active Coenzyme Form of Vitamin B12 (Cobalt-Corrinoid Cofactor)",
        "strength": "500 mcg per deep-red sugar-coated tablet",
        "purpose": "Acts as a methyl donor cofactor for methionine synthase, supporting myelin sheath integrity and erythropoiesis.",
        "moleculeColorHex": "#EC4899",
        "moleculeColorName": "Magenta Rose",
        "blendStem": "Mecobalamin_Molecule",
        "folder": "Melecobalamine",
        "medQuery": "Melecobalamine",
    })
    meco_data = {
        "medicine": "Melecobalamine",
        "verifiedBrandNote": "Verified Indian IP formulation: Mecobalamin (Methylcobalamin) IP 500 mcg in a deep-red light-protected sugar-coated tablet.",
        "source": "RCSB PDB Chemical Component Dictionary (COB_ideal.sdf) & PubChem CID 10898559",
        "unverifiedExcipientsNote": "PubChem 3D MMFF94 does not parameterize Cobalt(III) corrinoids; verified 3D idealized crystallographic coordinates come directly from RCSB PDB CCD entry COB (Co-Methylcobalamin).",
        "disclaimer": "Molecular coordinates represent the verified chemical structure of Co-Methylcobalamin (Cobalt centered inside the corrin ring), not microscopic crystal packing inside the tablet.",
        "activeIngredients": [meco_mol],
        "complexOrPolymerIngredients": [
            {"name": "Sugar-Coat & Light-Protective Matrix q.s.", "category": "Photoprotective Excipients", "note": "Sucrose/binder coating helps shield photolabile methylcobalamin from UV degradation."},
            {"name": "Titanium Dioxide IP & Red Coating Pigments", "category": "Inorganic Opacifier / Colorant", "note": "Extended inorganic lattice & coating pigments lacking a single small-molecule core structure."},
        ],
    }
    save_json("Melecobalamine", "melecobalamine_molecules.json", meco_data)

    # 4. Montair (Montelukast + Levocetirizine bilayer)
    mont_mol = parse_pubchem_prefix("mon", {
        "id": "montelukast",
        "name": "Montelukast (as Montelukast Sodium IP)",
        "shortLabel": "Montelukast",
        "role": "Active Pharmaceutical Ingredient (CysLT1 Leukotriene Receptor Antagonist)",
        "strength": "Montelukast Sodium IP eq. to Montelukast 10 mg",
        "purpose": "Blocks cysteinyl leukotriene receptors in airways to reduce bronchoconstriction and allergic airway inflammation.",
        "moleculeColorHex": "#14B8A6",
        "moleculeColorName": "Bright Teal",
        "blendStem": "Montelukast_Molecule",
        "folder": "Montair",
        "medQuery": "Montair",
    })
    levo_mol = parse_pubchem_prefix("lev", {
        "id": "levocetirizine",
        "name": "Levocetirizine (as Levocetirizine HCl IP)",
        "shortLabel": "Levocetirizine",
        "role": "Active Pharmaceutical Ingredient (Second-Generation H1 Antihistamine)",
        "strength": "Levocetirizine Hydrochloride IP 5 mg",
        "purpose": "Selectively antagonizes peripheral histamine H1 receptors to relieve sneezing, rhinorrhea, and allergic itching.",
        "moleculeColorHex": "#8B5CF6",
        "moleculeColorName": "Indigo Violet",
        "blendStem": "Levocetirizine_Molecule",
        "folder": "Montair",
        "medQuery": "Montair",
    })
    montair_data = {
        "medicine": "Montair",
        "verifiedBrandNote": "Verified Montair-LC Alu-Alu strip: Montelukast Sodium IP (eq. to 10 mg) + Levocetirizine HCl IP (5 mg) bilayered uncoated tablet (white/off-white & light pink-peach faces).",
        "source": "PubChem PUG-REST API (record_type=3d)",
        "unverifiedExcipientsNote": "Displayed 3D structures show verified parent acid/base 3D conformers; pharmaceutical salt counter-ions (Na+ and HCl) and bilayer core binders ('Excipients q.s.') are noted separately.",
        "disclaimer": "Bilayer tablet cutaway layers are illustrative visual groupings only and do not imply exact physical micro-segregation within manufactured Montair-LC tablets.",
        "activeIngredients": [mont_mol, levo_mol],
        "complexOrPolymerIngredients": [
            {"name": "Excipients q.s. (Bilayer Uncoated Matrix)", "category": "Tablet Core Binders & Disintegrants", "note": "Two compressed tablet layers formulated for stability inside moisture-barrier Alu-Alu blisters."},
            {"name": "Yellow Oxide of Iron & Red Oxide of Iron", "category": "Mineral Iron-Oxide Pigments", "note": "Printed on strip as layer colourants producing the light pink/peach layer; extended iron-oxide solids, not isolated organic molecules."},
        ],
    }
    save_json("Montair", "montair_molecules.json", montair_data)

    # 5. Zincovit (3 verified discrete vitamin molecules + honest representation of botanical extract, trace minerals, and polymeric coatings)
    vitc_mol = parse_pubchem_prefix("vitc", {
        "id": "ascorbic_acid",
        "name": "Ascorbic Acid (Vitamin C)",
        "shortLabel": "Vitamin C (Ascorbic Acid)",
        "role": "Water-Soluble Antioxidant Vitamin",
        "strength": "80 mg (verified Zincovit green-strip vitamin constituent)",
        "purpose": "Supports collagen synthesis, iron absorption, and cellular antioxidant defense.",
        "moleculeColorHex": "#06B6D4",
        "moleculeColorName": "Electric Cyan",
        "blendStem": "Ascorbic_Acid_Molecule",
        "folder": "Zincovit",
        "medQuery": "Zincovit",
    })
    vitb3_mol = parse_pubchem_prefix("vitb3", {
        "id": "niacinamide",
        "name": "Nicotinamide / Niacinamide (Vitamin B3)",
        "shortLabel": "Vitamin B3 (Niacinamide)",
        "role": "NAD+/NADP+ Precursor Vitamin",
        "strength": "18 mg (verified Zincovit green-strip vitamin constituent)",
        "purpose": "Precursor for cellular coenzymes NAD+ and NADP+ involved in energy metabolism.",
        "moleculeColorHex": "#F59E0B",
        "moleculeColorName": "Warm Amber",
        "blendStem": "Niacinamide_Molecule",
        "folder": "Zincovit",
        "medQuery": "Zincovit",
    })
    vitb2_mol = parse_pubchem_prefix("vitb2", {
        "id": "riboflavin",
        "name": "Riboflavin (Vitamin B2)",
        "shortLabel": "Vitamin B2 (Riboflavin)",
        "role": "Flavin Coenzyme Precursor (FMN / FAD)",
        "strength": "2.5 mg (verified Zincovit green-strip vitamin constituent)",
        "purpose": "Converted into FMN and FAD redox cofactors essential for cellular respiration.",
        "moleculeColorHex": "#A855F7",
        "moleculeColorName": "Violet Purple",
        "blendStem": "Riboflavin_Molecule",
        "folder": "Zincovit",
        "medQuery": "Zincovit",
    })
    zincovit_data = {
        "medicine": "Zincovit",
        "verifiedBrandNote": "Verified Apex Laboratories Zincovit green sugar/film-coated Alu-Alu nutraceutical tablet: Grape Seed Extract 50 mg + 12 Vitamins + 7 Essential Minerals.",
        "source": "PubChem PUG-REST API (record_type=3d) for verified discrete vitamin molecules",
        "unverifiedExcipientsNote": "Botanical extracts (Grape Seed Extract proanthocyanidin mixture), ionic trace mineral complexes (Zn, Mg, Mn, Cu, Se, Cr, I), remaining oil-soluble/vitamin cofactors, and polymeric coatings (INS 553(iii), 462, 901, 903, Methacrylic Acid Copolymer, CAP) are mixtures/polymers with no single discrete 3D molecule and are listed cleanly below instead of fabricating a synthetic structure.",
        "disclaimer": "Only chemically verified single-entity vitamins from the Zincovit formulation are shown as exact 3D molecular structures; Grape Seed Extract and mineral salts are mixtures/ionic lattices.",
        "activeIngredients": [vitc_mol, vitb3_mol, vitb2_mol],
        "complexOrPolymerIngredients": [
            {"name": "Grape Seed Extract (50 mg)", "category": "Botanical Polyphenol Mixture", "note": "Complex mixture of oligomeric proanthocyanidins (OPCs) and catechins — has NO single fixed 3D molecular formula or coordinate set."},
            {"name": "7 Essential Minerals (Zinc 17 mg, Mg, Mn, Cu, Se, Cr, I)", "category": "Inorganic Trace Mineral Salts", "note": "Ionic inorganic salts (Zinc Sulphate etc.) represented scientifically as ionic mineral nutrition rather than covalent organic molecules."},
            {"name": "Remaining 9 Vitamins (A, B1, B5, B6, B12, D3, E, Folic Acid, Biotin)", "category": "Co-formulated Micronutrients", "note": "Part of the 12-vitamin multivitamin blend; three flagship water-soluble vitamins (C, B3, B2) are modeled in full 3D above."},
            {"name": "Glazing & Enteric Polymer System (INS 553(iii), 462, 901, 903, Methacrylic Copolymer, CAP)", "category": "Film/Sugar-Coat Polymers", "note": "High-molecular-weight coating polymers and waxes giving the glossy dark-green protective shell."},
        ],
    }
    save_json("Zincovit", "zincovit_molecules.json", zincovit_data)


if __name__ == "__main__":
    main()
