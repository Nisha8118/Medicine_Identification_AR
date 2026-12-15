"""
Parses verified PubChem PUG-REST 3D conformer JSON and PropertyTable JSON files
into a clean canonical JSON dataset for both Blender 5.2 and Three.js.

Strictly uses only real PubChem coordinates, elements, bonds, and properties.
Never fabricates or estimates atomic geometry.
"""

import json
import os
import sys

ELEMENT_META = {
    1:  {"symbol": "H",  "name": "Hydrogen", "cpkHex": 0xF8FAFC, "radius": 0.24, "vdw": 1.20},
    6:  {"symbol": "C",  "name": "Carbon",   "cpkHex": 0x334155, "radius": 0.40, "vdw": 1.70},
    7:  {"symbol": "N",  "name": "Nitrogen", "cpkHex": 0x2563EB, "radius": 0.38, "vdw": 1.55},
    8:  {"symbol": "O",  "name": "Oxygen",   "cpkHex": 0xDC2626, "radius": 0.37, "vdw": 1.52},
    9:  {"symbol": "F",  "name": "Fluorine", "cpkHex": 0x22C55E, "radius": 0.35, "vdw": 1.47},
    12: {"symbol": "Mg", "name": "Magnesium","cpkHex": 0x10B981, "radius": 0.45, "vdw": 1.73},
    15: {"symbol": "P",  "name": "Phosphorus","cpkHex": 0xF97316,"radius": 0.44, "vdw": 1.80},
    16: {"symbol": "S",  "name": "Sulfur",   "cpkHex": 0xEAB308, "radius": 0.46, "vdw": 1.80},
    17: {"symbol": "Cl", "name": "Chlorine", "cpkHex": 0x16A34A, "radius": 0.46, "vdw": 1.75},
    27: {"symbol": "Co", "name": "Cobalt",   "cpkHex": 0xEC4899, "radius": 0.50, "vdw": 1.92},
    30: {"symbol": "Zn", "name": "Zinc",     "cpkHex": 0x64748B, "radius": 0.46, "vdw": 1.39},
}


def parse_pubchem_compound(json_3d_path, props_path, iupac_path, resolve_path, extra_meta):
    with open(json_3d_path, "r", encoding="utf-8") as f:
        rec = json.load(f)["PC_Compounds"][0]
    with open(props_path, "r", encoding="utf-8") as f:
        props = json.load(f)["PropertyTable"]["Properties"][0]
    with open(iupac_path, "r", encoding="utf-8") as f:
        iupac = json.load(f)["PropertyTable"]["Properties"][0].get("IUPACName", "Not available")
    with open(resolve_path, "r", encoding="utf-8") as f:
        res_props = json.load(f)["properties"]["PropertyTable"]["Properties"][0]

    aids = rec["atoms"]["aid"]
    elems = rec["atoms"]["element"]
    conf = rec["coords"][0]["conformers"][0]
    xs, ys, zs = conf["x"], conf["y"], conf["z"]

    # Center coordinates around molecular centroid cleanly
    n_atoms = len(aids)
    cx = sum(xs) / n_atoms
    cy = sum(ys) / n_atoms
    cz = sum(zs) / n_atoms

    b_a1 = rec["bonds"]["aid1"]
    b_a2 = rec["bonds"]["aid2"]
    b_ord = rec["bonds"]["order"]

    # Build neighbor map so inspector reports verified chemical connectivity
    aid_to_idx = {aid: i for i, aid in enumerate(aids)}
    neighbors = {aid: [] for aid in aids}
    for u, v, o in zip(b_a1, b_a2, b_ord):
        su = ELEMENT_META.get(elems[aid_to_idx[u]], {}).get("symbol", str(elems[aid_to_idx[u]]))
        sv = ELEMENT_META.get(elems[aid_to_idx[v]], {}).get("symbol", str(elems[aid_to_idx[v]]))
        neighbors[u].append(f"{sv}#{v} (order {o})")
        neighbors[v].append(f"{su}#{u} (order {o})")

    atoms_out = []
    elem_counts = {}
    for i, aid in enumerate(aids):
        z_num = elems[i]
        em = ELEMENT_META[z_num]
        sym = em["symbol"]
        elem_counts[sym] = elem_counts.get(sym, 0) + 1
        atoms_out.append({
            "idx": i,
            "aid": aid,
            "atomicNumber": z_num,
            "symbol": sym,
            "name": em["name"],
            "cpkHex": f"0x{em['cpkHex']:06X}",
            "radius": em["radius"],
            "x": round(xs[i] - cx, 4),
            "y": round(ys[i] - cy, 4),
            "z": round(zs[i] - cz, 4),
            "rawX": round(xs[i], 4),
            "rawY": round(ys[i], 4),
            "rawZ": round(zs[i], 4),
            "bondedTo": neighbors[aid],
        })

    bonds_out = [
        {"idx": i, "a": aid_to_idx[u], "b": aid_to_idx[v], "aid1": u, "aid2": v, "order": int(o)}
        for i, (u, v, o) in enumerate(zip(b_a1, b_a2, b_ord))
    ]

    # Present elements ordered sensibly
    order_pref = ["C", "H", "O", "N", "Cl", "F", "S", "P", "Zn", "Mg", "Co"]
    present_elements = [
        {
            "symbol": s,
            "name": next(em["name"] for em in ELEMENT_META.values() if em["symbol"] == s),
            "atomicNumber": next(k for k, em in ELEMENT_META.items() if em["symbol"] == s),
            "count": elem_counts[s],
            "cpkHex": f"0x{next(em['cpkHex'] for em in ELEMENT_META.values() if em['symbol'] == s):06X}",
        }
        for s in order_pref if s in elem_counts
    ]

    return {
        "id": extra_meta["id"],
        "name": extra_meta["name"],
        "role": extra_meta["role"],
        "strength": extra_meta["strength"],
        "purpose": extra_meta["purpose"],
        "cid": props["CID"],
        "formula": props["MolecularFormula"],
        "molecularWeight": f"{props['MolecularWeight']} g/mol",
        "exactMass": f"{props['ExactMass']} Da",
        "xlogp": props.get("XLogP"),
        "tpsa": props.get("TPSA"),
        "iupacName": iupac,
        "smiles": res_props.get("SMILES", ""),
        "inchikey": res_props.get("InChIKey", ""),
        "pubchemUrl": f"https://pubchem.ncbi.nlm.nih.gov/compound/{props['CID']}",
        "blendFilename": extra_meta["blendFilename"],
        "glbUrl": extra_meta["glbUrl"],
        "blendDownloadUrl": extra_meta["blendDownloadUrl"],
        "elements": present_elements,
        "atomCount": len(atoms_out),
        "bondCount": len(bonds_out),
        "atoms": atoms_out,
        "bonds": bonds_out,
        "disclaimer": (
            "Verified PubChem 3D conformer geometry. Shows the molecular structure of the isolated active "
            "ingredient and does not claim the physical spatial arrangement inside the manufactured tablet."
        ),
    }


def main():
    scratch = r"C:\Users\R N ARJUN\.gemini\antigravity\brain\55cae6d9-e7ba-4cbf-96f2-fda709b0950c\scratch"
    root_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    out_dir = os.path.join(root_dir, "Animations", "Acemiz", "Data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "acemiz_molecules.json")

    ace = parse_pubchem_compound(
        os.path.join(scratch, "ace_3d.json"),
        os.path.join(scratch, "ace_props.json"),
        os.path.join(scratch, "ace_iupac.json"),
        os.path.join(scratch, "ace_res.json"),
        {
            "id": "aceclofenac",
            "name": "Aceclofenac IP",
            "role": "Active Pharmaceutical Ingredient (NSAID · COX Inhibitor)",
            "strength": "100 mg per Acemiz PLUS film-coated tablet",
            "purpose": "Reduces prostaglandin-mediated pain and inflammation in musculoskeletal disorders.",
            "blendFilename": "Aceclofenac_Molecule.blend",
            "glbUrl": "/animations/Acemiz/GLB/Aceclofenac_Molecule.glb",
            "blendDownloadUrl": "/download-blend?medicine=Acemiz&animation=Aceclofenac_Molecule",
        },
    )

    para = parse_pubchem_compound(
        os.path.join(scratch, "para_3d.json"),
        os.path.join(scratch, "para_props.json"),
        os.path.join(scratch, "para_iupac.json"),
        os.path.join(scratch, "para_res.json"),
        {
            "id": "paracetamol",
            "name": "Paracetamol IP (Acetaminophen)",
            "role": "Active Pharmaceutical Ingredient (Analgesic / Antipyretic)",
            "strength": "325 mg per Acemiz PLUS film-coated tablet (absent in plain Acemiz 100 mg)",
            "purpose": "Central analgesic & antipyretic paired with Aceclofenac on verified Acemiz PLUS dataset strips.",
            "blendFilename": "Paracetamol_Molecule.blend",
            "glbUrl": "/animations/Acemiz/GLB/Paracetamol_Molecule.glb",
            "blendDownloadUrl": "/download-blend?medicine=Acemiz&animation=Paracetamol_Molecule",
        },
    )

    payload = {
        "medicine": "Acemiz",
        "verifiedBrandNote": "Verified from ML_Backend/dataset/Pharmassist/raw/Acemiz strips: Acemiz® PLUS (Aceclofenac IP 100 mg + Paracetamol IP 325 mg, Lupin Ltd.).",
        "source": "PubChem PUG-REST API (record_type=3d)",
        "unverifiedExcipientsNote": "Strip states 'Excipients q.s.' and 'Colours: Sunset Yellow FCF & Titanium Dioxide IP'; unverified core binder molecular structures are intentionally omitted.",
        "activeIngredients": [ace, para],
    }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Wrote canonical molecular data: {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
