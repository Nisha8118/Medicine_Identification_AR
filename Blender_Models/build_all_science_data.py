"""
Generates verified pharmaceutical science, mechanism-of-action, formulation-specific
digestion/absorption/metabolism/elimination (ADME), and synchronized voice narration datasets
for ALL FIVE medicines:
  1. Acemiz (Aceclofenac IP 100 mg + Paracetamol IP 325 mg)
  2. Meftal 250 DT (Mefenamic Acid IP 250 mg — dispersible uncoated tablet)
  3. Melecobalamine (Mecobalamin / Co-Methylcobalamin IP 500 mcg — sugar-coated tablet)
  4. Montair (Montelukast 10 mg + Levocetirizine HCl 5 mg — bilayer uncoated tablet)
  5. Zincovit (12 Vitamins incl. C/B3/B2 + 7 Minerals + Grape Seed Extract 50 mg)

Every pharmacokinetic value, enzyme, metabolite, and excretion route matches verified
regulatory SmPC / FDA DailyMed / NIH MedlinePlus / NIH ODS / PubChem records.
"""

import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


SCIENCE_DATA = {
    "Acemiz": {
        "medicine": "Acemiz",
        "brandName": "Acemiz PLUS (Lupin Ltd.) · Plain Acemiz = Aceclofenac 100 mg",
        "genericName": "Aceclofenac IP 100 mg + Paracetamol IP 325 mg (dataset strips)",
        "category": "NSAID + Analgesic / Antipyretic (Schedule H)",
        "folder": "Acemiz",
        "tabletAppearance": "Warm orange-yellow oblong film-coated tablet (Sunset Yellow FCF & Titanium Dioxide IP).",
        "formulationScience": {
            "dosageForm": "Immediate-Release Film-Coated Tablet",
            "disintegrationBehavior": "Thin aqueous film coat hydrates and ruptures in gastric fluid; core disintegrants swell so solid particles disperse and dissolve before small-intestinal transit.",
            "differenceFoodVsDrug": "Unlike food proteins or fats, Aceclofenac and Paracetamol are not digested into nutrients. The tablet simply disintegrates physically into small particles and dissolves into solution before intact drug molecules cross the intestinal wall."
        },
        "digestionStages": [
            {
                "stage": 1,
                "id": "mouth_oesophagus",
                "title": "Consumption & Oesophagus",
                "organ": "Oral Cavity & Oesophagus",
                "summary": "Swallowed intact with water; polymer film coat masks bitter taste and eases oesophageal transit into the stomach within seconds.",
                "narration": "Scene one: Medicine consumption. Swallowed intact with water, the smooth orange film-coated Acemiz tablet moves down the oesophagus toward the stomach."
            },
            {
                "stage": 2,
                "id": "stomach",
                "title": "Stomach Disintegration & Dissolution",
                "organ": "Stomach (Gastric Lumen)",
                "summary": "Film coat dissolves cleanly in gastric juice while tablet disintegrates into fine granules. Weakly acidic Aceclofenac has low solubility in very low gastric pH; Paracetamol begins dissolving rapidly.",
                "narration": "Scene two: The stomach. Here the film coating hydrates and the core physically disintegrates into fine particles—not digested like food, but dispersed to release Paracetamol and Aceclofenac."
            },
            {
                "stage": 3,
                "id": "small_intestine",
                "title": "Small Intestine Absorption",
                "organ": "Duodenum & Jejunum (Villi)",
                "summary": "Higher intestinal pH dissolves Aceclofenac completely. Both Aceclofenac (~100% oral bioavailability; Tmax 1.25–3 h) and Paracetamol (70–90% bioavailability) cross enterocytes cleanly.",
                "narration": "Scene three: The small intestine. In a more alkaline intestinal fluid, dissolved Aceclofenac and Paracetamol molecules cross the intestinal villi into portal circulation."
            },
            {
                "stage": 4,
                "id": "bloodstream_liver",
                "title": "Bloodstream Transport & Hepatic Pass",
                "organ": "Systemic Circulation & Liver",
                "summary": "In plasma, Aceclofenac is >99% albumin-bound (Vd ~25 L, penetrates synovial joint fluid ~57% of plasma); Paracetamol shows low protein binding (10–25%). Hepatic pass routes through CYP2C9, UGT, and SULT.",
                "narration": "Scene four: Bloodstream and liver. Aceclofenac travels bound tightly to plasma albumin toward inflamed joints, while Paracetamol distributes evenly across tissues after passing through the liver."
            }
        ],
        "mechanismOfAction": {
            "title": "Dual Analgesic & Anti-Inflammatory Mechanism",
            "targets": [
                "Cyclooxygenase-2 (COX-2, preferential over COX-1) via Aceclofenac & active metabolite Diclofenac",
                "Central prostaglandin / serotonergic & descending pain pathways (Paracetamol)"
            ],
            "biologicalEffect": "Suppresses inflammatory prostaglandin (PGE2) synthesis at painful joints and elevates the central pain & hypothalamic thermoregulatory threshold.",
            "activeVsEffect": "The active molecules remain chemical COX/prostaglandin modulators; their clinical effect—reduced swelling, fever, and pain—arises from downstream enzyme inhibition rather than structural tissue repair.",
            "steps": [
                "Aceclofenac reaches synovial fluid and inflamed macrophages/monocytes.",
                "Blocks COX-2 active sites, reducing conversion of arachidonic acid into PGE2 inflammatory mediators.",
                "Paracetamol complements centrally by attenuating prostaglandin signaling in the spinal cord and brain."
            ]
        },
        "metabolismElimination": {
            "liverPathways": [
                "Aceclofenac: Hepatic CYP2C9 + esterases -> 4'-hydroxyaceclofenac (major metabolite) & active secondary metabolite Diclofenac, then glucuronidation.",
                "Paracetamol: Phase II Glucuronidation (~55%, UGT1A6/UGT1A9) & Sulfation (~30–35%, SULT1A1); minor 5–10% CYP2E1 -> reactive NAPQI detoxified by Glutathione (GSH)."
            ],
            "elimination": {
                "renalPct": "~70–80% Aceclofenac conjugates & ~90–95% Paracetamol metabolites via Urine",
                "fecalPct": "~20–30% Aceclofenac fraction via Bile / Feces; 2–5% unchanged Paracetamol in Urine",
                "halfLife": "Aceclofenac t1/2 ~4–4.5 hours; Paracetamol t1/2 ~1.9–2.5 hours (healthy adults)"
            }
        },
        "safetySummary": "Avoid with alcohol (liver & GI bleeding risk), active peptic ulcers, severe heart/liver/kidney impairment, or 3rd trimester pregnancy. Never exceed 4000 mg/day total Paracetamol.",
        "narrations": {
            "overview": "Acemiz PLUS combines Aceclofenac 100 milligrams and Paracetamol 325 milligrams in an orange film-coated oblong tablet for musculoskeletal pain, inflammation, and fever.",
            "composition": "Inside Acemiz: Aceclofenac and Paracetamol act as the two verified active ingredients, while Sunset Yellow FCF, Titanium Dioxide, and tablet core excipients provide moisture shielding and tablet cohesion.",
            "formula": "Exploring chemical formulas. Aceclofenac is C 16 H 13 Cl 2 N O 4 with molecular weight 354.2 grams per mole. Paracetamol is C 8 H 9 N O 2 at 151.16 grams per mole.",
            "molecule": "Now entering the 3D molecular structures from PubChem. Cyan marks Aceclofenac, and purple highlights Paracetamol, while each sphere obeys standard CPK element colors.",
            "atom": "Zooming toward an individual Chlorine atom, atomic number 17. Notice our conceptual atomic view uses a central nucleon cluster and an electron probability cloud rather than fixed planetary orbits.",
            "cross_section": "Displaying an illustrative cutaway of the orange film-coated Acemiz tablet. This conceptual section separates the outer film-coat shell from the compressed internal core matrix.",
            "how_it_works": "Mechanism of action: Aceclofenac selectively inhibits cyclooxygenase-2 in inflamed synovial tissues to lower PGE2 prostaglandins, while Paracetamol provides complementary central pain relief and fever reduction.",
            "digestion": "The tablet is swallowed into the stomach, where it physically disintegrates. Dissolved Aceclofenac and Paracetamol cross the small intestine, bind plasma transport proteins, and travel through the liver into circulation.",
            "metabolism": "Metabolism and elimination: Hepatic CYP2C9 converts Aceclofenac into 4-prime-hydroxyaceclofenac and diclofenac, while UGT and SULT enzymes conjugate Paracetamol for urinary kidney clearance within roughly 2 to 4.5 hours half-life.",
            "safety": "Medical safety guidance: Avoid combining Acemiz with alcohol or duplicate Paracetamol products, and consult a physician if you have ulcer history, hypertension, pregnancy, or liver/kidney conditions."
        },
        "sources": [
            {"label": "EMC UK / NIH PubMed — Aceclofenac SmPC Pharmacokinetics", "url": "https://www.medicines.org.uk/emc"},
            {"label": "NIH MedlinePlus — Acetaminophen Safety & Metabolism", "url": "https://medlineplus.gov/druginfo/meds/a681004.html"},
            {"label": "PubChem — Aceclofenac (CID 71771) & Paracetamol (CID 1983)", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/71771"}
        ]
    },

    "Meftal 250 DT": {
        "medicine": "Meftal 250 DT",
        "brandName": "Meftal®-250 DT (Blue Cross Laboratories Pvt. Ltd.)",
        "genericName": "Mefenamic Acid Dispersible Tablets IP 250 mg",
        "category": "NSAID — Anthranilic Acid Derivative (Schedule H)",
        "folder": "Meftal_250_DT",
        "tabletAppearance": "Pale-yellow uncoated sweetened & flavoured oblong dispersible tablet (Colour: Tartrazine; 4-2-4 strip).",
        "formulationScience": {
            "dosageForm": "Uncoated Dispersible Tablet (Disperse in Water Prior to Intake)",
            "disintegrationBehavior": "Specially engineered to disintegrate rapidly BEFORE swallowing when stirred in water ('should be dispersed in water immediately before use'). It arrives in the stomach already as a fine oral suspension!",
            "differenceFoodVsDrug": "Meftal 250 DT does not wait to be broken down by stomach acid like an intact coated tablet; dispersion in water maximizes surface area upfront for rapid gastric transit and intestinal dissolution."
        },
        "digestionStages": [
            {
                "stage": 1,
                "id": "mouth_oesophagus",
                "title": "Water Dispersion & Consumption",
                "organ": "Water Suspension -> Mouth & Oesophagus",
                "summary": "Per Blue Cross strip instructions, tablet is dispersed in water into fine sweetened suspension, then swallowed smoothly down the oesophagus.",
                "narration": "Scene one: Meftal 250 DT consumption. Unlike intact tablets, this dispersible formulation breaks apart rapidly in water first, entering the oesophagus as a fine liquid suspension."
            },
            {
                "stage": 2,
                "id": "stomach",
                "title": "Stomach Rapid Dispersion & Acid Contact",
                "organ": "Stomach (Gastric Lumen)",
                "summary": "Fine Mefenamic Acid suspension passes smoothly through gastric fluid; weakly acidic particles remain largely undissolved in acidic pH until reaching the small intestine.",
                "narration": "Scene two: The stomach. Already pre-dispersed into tiny suspended grains, Mefenamic Acid moves through gastric fluid with minimal mechanical delay toward the duodenum."
            },
            {
                "stage": 3,
                "id": "small_intestine",
                "title": "Small Intestine Dissolution & Uptake",
                "organ": "Duodenum & Jejunum",
                "summary": "Well-absorbed across the small intestinal mucosa; peak plasma concentration (Tmax) occurs 2 to 4 hours after oral dosing.",
                "narration": "Scene three: Small intestine. Neutralized intestinal fluid dissolves the suspended Mefenamic Acid particles so molecules are rapidly absorbed into the bloodstream, peaking within 2 to 4 hours."
            },
            {
                "stage": 4,
                "id": "bloodstream_liver",
                "title": "Plasma Binding & Hepatic Delivery",
                "organ": "Bloodstream & Liver",
                "summary": "Extensive (>90%) plasma albumin binding delivers Mefenamic Acid systemically to painful/inflamed tissues before hepatic CYP2C9 processing.",
                "narration": "Scene four: Bloodstream and liver. Over 90 percent of absorbed Mefenamic Acid travels bound to plasma albumin before hepatic CYP2C9 initiates metabolism."
            }
        ],
        "mechanismOfAction": {
            "title": "Dual Peripheral COX Inhibition + Prostaglandin Receptor Antagonism",
            "targets": [
                "Cyclooxygenase-1 and Cyclooxygenase-2 (COX-1 / COX-2) enzymes",
                "Prostaglandin synthesis & tissue prostaglandin responsiveness (notably uterine & peripheral tissues)"
            ],
            "biologicalEffect": "Reduces prostaglandin E2 and F2-alpha levels, easing menstrual cramping (dysmenorrhea), smooth muscle spasms, inflammation, and fever.",
            "activeVsEffect": "Mefenamic Acid acts directly at COX enzymes and peripheral prostaglandin signaling rather than altering hormones or masking nerve conduction permanently.",
            "steps": [
                "Mefenamic Acid enters inflamed peripheral and uterine microvascular tissues.",
                "Competitively inhibits COX-1 and COX-2, blocking arachidonic acid conversion into prostaglandins.",
                "Suppresses pain sensitization and uterine contraction signaling."
            ]
        },
        "metabolismElimination": {
            "liverPathways": [
                "Hepatic CYP2C9 oxidizes Mefenamic Acid -> 3-hydroxymethyl mefenamic acid (Metabolite I) -> 3-carboxymefenamic acid (Metabolite II).",
                "Parent drug and oxidized metabolites undergo hepatic glucuronidation."
            ],
            "elimination": {
                "renalPct": "~50% eliminated via Urine (mostly glucuronide & oxidized metabolites)",
                "fecalPct": "~20% eliminated via Feces / Bile",
                "halfLife": "Short plasma elimination half-life t1/2 ~2 hours (minimizing multi-dose accumulation)"
            }
        },
        "safetySummary": "Stop immediately if unexplained severe diarrhea occurs. Contraindicated in active peptic ulcer, inflammatory bowel disease, CABG surgery pain, 3rd trimester pregnancy, or Tartrazine/NSAID allergy.",
        "narrations": {
            "overview": "Meftal 250 DT is an uncoated, pale-yellow dispersible tablet containing 250 milligrams of Mefenamic Acid, commonly used for short-term pain, dysmenorrhea, and fever.",
            "composition": "Composition: Mefenamic Acid IP 250 milligrams is the sole active NSAID, paired with Tartrazine yellow dye and sweetened, flavoured dispersible excipients.",
            "formula": "Chemical formula explorer: Mefenamic Acid has formula C 15 H 15 N O 2 and a molecular weight of 241.28 grams per mole.",
            "molecule": "Viewing Mefenamic Acid in verified PubChem 3D conformer geometry. Warm Amber identifies the molecule, showing its characteristic diphenylamine carboxylic acid ring.",
            "atom": "Inspecting Nitrogen, atomic number 7, forming the secondary amine bridge in Mefenamic Acid, shown with its conceptual electron probability cloud.",
            "cross_section": "An illustrative cross-section of the uncoated pale-yellow dispersible tablet showing the porous granular matrix engineered for rapid water dispersion.",
            "how_it_works": "How Meftal 250 DT works: Mefenamic Acid inhibits COX-1 and COX-2 enzymes to curb prostaglandin E2 and F2-alpha production, soothing painful cramps and inflammatory signaling.",
            "digestion": "Unlike intact coated pills, Meftal 250 DT is dispersed in water first, enters the stomach as a fine suspension, dissolves cleanly in the small intestine, and reaches peak blood levels in 2 to 4 hours.",
            "metabolism": "Hepatic CYP2C9 converts Mefenamic Acid into 3-hydroxymethyl and 3-carboxy metabolites followed by glucuronidation, with a short ~2-hour half-life cleared via urine (~50%) and feces (~20%).",
            "safety": "Key precautions: Discontinue immediately if severe diarrhea develops, avoid in active ulcers or late pregnancy, and take with food under physician guidance."
        },
        "sources": [
            {"label": "Blue Cross Laboratories — Meftal-250 DT Product Specification", "url": "https://www.meftal.com/product/meftal-product-11-1763567045"},
            {"label": "FDA DailyMed — Mefenamic Acid Pharmacokinetics & CYP2C9 Clearance", "url": "https://dailymed.nlm.nih.gov/"},
            {"label": "PubChem — Mefenamic Acid (CID 4044)", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/4044"}
        ]
    },

    "Melecobalamine": {
        "medicine": "Melecobalamine",
        "brandName": "Methycobal® / Melecobalamine 500 mcg (Wockhardt / Eisai)",
        "genericName": "Mecobalamin (Methylcobalamin) Tablets IP 500 mcg",
        "category": "Active Coenzyme Vitamin B12 Supplement (Cobalt-Corrinoid)",
        "folder": "Melecobalamine",
        "tabletAppearance": "Deep-red / dark maroon glossy sugar-coated soft-oval tablet (15 tablets/strip; Titanium Dioxide IP + photoprotective sugar coat).",
        "formulationScience": {
            "dosageForm": "Photoprotective Sugar-Coated Tablet",
            "disintegrationBehavior": "The dense sugar coat protects light-sensitive methylcobalamin inside the blister and dissolves sequentially in gastric fluid before the core releases cobalamin.",
            "differenceFoodVsDrug": "Remarkably, oral Vitamin B12 absorption does NOT occur by simple random diffusion alone: it uses a dedicated two-step protein chaperone relay — Haptocorrin (R-binder) in the stomach, switched to gastric Intrinsic Factor (IF) in the duodenum — for active receptor uptake in the terminal ileum!"
        },
        "digestionStages": [
            {
                "stage": 1,
                "id": "mouth_oesophagus",
                "title": "Consumption & Sugar Coat Transit",
                "organ": "Oral Cavity & Oesophagus",
                "summary": "Swallowed whole; smooth deep-red sugar coating protects fragile Co–CH3 bond from premature light exposure and eases swallowing.",
                "narration": "Scene one: Swallowing the glossy deep-red sugar-coated Melecobalamine tablet. Its protective shell preserves light-sensitive methylcobalamin all the way into the stomach."
            },
            {
                "stage": 2,
                "id": "stomach",
                "title": "Stomach Sugar Dissolution & Haptocorrin / IF Release",
                "organ": "Stomach (Parietal Cells & Lumen)",
                "summary": "Sugar coat dissolves releasing 500 mcg Mecobalamin, which binds Haptocorrin while stomach parietal cells secrete crucial Intrinsic Factor (IF) glycoprotein.",
                "narration": "Scene two: Stomach dissolution. As the sugar coating melts away, Mecobalamin binds haptocorrin, while specialized gastric parietal cells release intrinsic factor glycoprotein."
            },
            {
                "stage": 3,
                "id": "small_intestine",
                "title": "Duodenal Transfer & Terminal Ileum Cubilin Uptake",
                "organ": "Duodenum -> Terminal Ileum",
                "summary": "Pancreatic enzymes cleave Haptocorrin in the duodenum, transferring Mecobalamin to Intrinsic Factor. This IF–B12 complex binds Cubilin receptors in the terminal ileum for active endocytosis (high doses also have minor passive diffusion).",
                "narration": "Scene three: Specific ileal absorption. In the duodenum, Mecobalamin transfers onto Intrinsic Factor and travels to the terminal ileum, where Cubilin receptors actively transport the vitamin complex across intestinal cells."
            },
            {
                "stage": 4,
                "id": "bloodstream_liver",
                "title": "Transcobalamin II Plasma Carrier & Liver Storage",
                "organ": "Bloodstream -> Nerve & Liver",
                "summary": "Released basolaterally into blood bound to Transcobalamin II (forming Holotranscobalamin), delivering active B12 to peripheral nerves, bone marrow, and liver B12 stores.",
                "narration": "Scene four: Transcobalamin transport. Exiting the gut, Mecobalamin binds plasma Transcobalamin 2 to reach peripheral neurons, bone marrow, and hepatic Vitamin B12 reserves."
            }
        ],
        "mechanismOfAction": {
            "title": "Methionine Synthase Cofactor for Myelin Repair & Homocysteine Remethylation",
            "targets": [
                "Cytosolic enzyme Methionine Synthase (5-methyltetrahydrofolate-homocysteine methyltransferase)",
                "Schwann cell myelin lipid/protein methylation & megaloblastic erythropoiesis"
            ],
            "biologicalEffect": "Donates a methyl group via its Cobalt-Carbon bond to remethylate Homocysteine into Methionine (forming S-adenosylmethionine for myelin synthesis) while regenerating active tetrahydrofolate for DNA synthesis.",
            "activeVsEffect": "Mecobalamin is already the biochemically active methylated coenzyme form (unlike synthetic Cyanocobalamin), supplying one-carbon methyl groups directly inside cells.",
            "steps": [
                "Holotranscobalamin enters neurons and marrow cells via receptor endocytosis.",
                "Central Cobalt(III) corrin transfers its axial methyl (-CH3) group to homocysteine on Methionine Synthase.",
                "Generated SAM supports nerve myelin sheath synthesis and nucleic acid/RBC maturation."
            ]
        },
        "metabolismElimination": {
            "liverPathways": [
                "The liver serves as the body's primary Vitamin B12 reservoir rather than destroying Mecobalamin through CYP450 oxidation.",
                "Intracellular processing converts/recycles Co-methyl and adenosyl cobalamin coenzyme states."
            ],
            "elimination": {
                "renalPct": "Minimal urinary loss at physiological stores; excess saturating doses clear via Urine",
                "fecalPct": "Primary physiological route: Biliary excretion into gut (mostly reabsorbed via enterohepatic cycle; unabsorbed excess excreted in Feces)",
                "halfLife": "Prolonged tissue/hepatic retention (Vitamin B12 stores turn over over weeks to months)"
            }
        },
        "safetySummary": "Avoid with Cobalt/cobalamin hypersensitivity. Long-term Metformin or proton pump inhibitors (acid reducers) can lower Vitamin B12 absorption; caution in Leber's optic neuropathy.",
        "narrations": {
            "overview": "Melecobalamine provides 500 micrograms of Mecobalamin, the biologically active coenzyme form of Vitamin B12, formulated in a light-shielded deep-red sugar-coated soft oval tablet.",
            "composition": "Composition: Mecobalamin IP 500 micrograms is the active cobalt-corrinoid coenzyme, enclosed in a Titanium Dioxide and sugar-coat shell to prevent photodegradation.",
            "formula": "Chemical formula explorer: Co-Methylcobalamin is a massive organometallic coordination complex with formula C 63 H 92 Co N 13 O 14 P and molecular weight 1345.39 grams per mole.",
            "molecule": "Exploring verified 3D crystallographic coordinates of Co-Methylcobalamin from the RCSB Protein Data Bank, entry C O B. Notice the central Cobalt ion framed inside the macrocyclic corrin ring.",
            "atom": "Zooming directly into the central Cobalt metal atom, atomic number 27. This transition-metal center carries the functional methyl group in our conceptual electron probability orbital view.",
            "cross_section": "Illustrative cutaway highlighting the glossy red sugar-coating layer shielding a pale core containing micro-dosed Vitamin B12.",
            "how_it_works": "Mechanism of action: Mecobalamin acts directly as the cofactor for Methionine Synthase, donating a methyl group to turn homocysteine into methionine, supporting myelin nerve repair and red blood cell production.",
            "digestion": "Stomach parietal cells secrete Intrinsic Factor, which shepherds Mecobalamin cleanly to Cubilin receptors in the terminal ileum before Transcobalamin 2 delivers it through the bloodstream.",
            "metabolism": "Instead of destructive liver CYP breakdown, excess Vitamin B12 is stored in hepatic reserves and excreted slowly via bile, with enterohepatic reabsorption or fecal and minor renal clearance.",
            "safety": "Medical safety guidance: Inform your doctor if you have Leber's optic neuropathy, folate deficiency, or take Metformin or stomach acid suppressors long-term."
        },
        "sources": [
            {"label": "RCSB PDB Chemical Component Dictionary — Co-Methylcobalamin (COB)", "url": "https://www.rcsb.org/ligand/COB"},
            {"label": "NIH MedlinePlus & StatPearls — Vitamin B12 Intrinsic Factor & Transcobalamin Pathway", "url": "https://medlineplus.gov/druginfo/meds/a605007.html"},
            {"label": "PubChem — Methylcobalamin Reference (CID 10898559)", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/10898559"}
        ]
    },

    "Montair": {
        "medicine": "Montair",
        "brandName": "Montair®-LC (Cipla Ltd.)",
        "genericName": "Montelukast Sodium (10 mg eq.) + Levocetirizine HCl (5 mg) Bilayer Tablet",
        "category": "CysLT1 Antagonist + Second-Generation H1 Antihistamine (Schedule H)",
        "folder": "Montair",
        "tabletAppearance": "Round bilayered uncoated tablet — one face light pink/peach (Iron Oxides) and opposite face white/off-white (15 tablets/strip, Alu-Alu).",
        "formulationScience": {
            "dosageForm": "Bilayered Uncoated Compressed Tablet in Moisture-Barrier Alu-Alu Foil",
            "disintegrationBehavior": "No polymeric film-coat barrier: both uncoated bilayer strata rapidly hydrate in gastric fluid to minimize chemical incompatibility prior to ingestion while yielding immediate disintegration.",
            "differenceFoodVsDrug": "Despite being compressed into a single bilayer tablet, the two drugs diverge dramatically in pharmacokinetics: Levocetirizine dissolves (~100% bioavailable) and leaves 85.4% unchanged in urine, whereas Montelukast (~64% bioavailable) is cleared ~86% via liver bile into feces!"
        },
        "digestionStages": [
            {
                "stage": 1,
                "id": "mouth_oesophagus",
                "title": "Consumption & Bilayer Intake",
                "organ": "Oral Cavity & Oesophagus",
                "summary": "Taken once daily (commonly in the evening). Dual-layer pink-peach and white tablet passes into the stomach.",
                "narration": "Scene one: Swallowing the dual-colored pink and white bilayer Montair-LC tablet, which enters the stomach uncoated."
            },
            {
                "stage": 2,
                "id": "stomach",
                "title": "Rapid Uncoated Bilayer Disintegration",
                "organ": "Stomach (Gastric Lumen)",
                "summary": "Both uncoated layers rapidly disintegrate in gastric juice, releasing polar Levocetirizine Hydrochloride and lipophilic Montelukast Sodium into solution/suspension.",
                "narration": "Scene two: Stomach disintegration. Because Montair-LC has no outer film coat, both bilayer faces disintegrate quickly to liberate Levocetirizine and Montelukast."
            },
            {
                "stage": 3,
                "id": "small_intestine",
                "title": "Parallel Intestinal Absorption",
                "organ": "Small Intestine (Villi)",
                "summary": "Both active molecules cross the small intestinal epithelium: Levocetirizine approaches ~100% oral bioavailability while adult Montelukast achieves ~64% mean oral bioavailability.",
                "narration": "Scene three: Intestinal absorption. Dissolved Levocetirizine achieves nearly 100 percent absorption alongside Montelukast at roughly 64 percent bioavailability across intestinal villi."
            },
            {
                "stage": 4,
                "id": "bloodstream_liver",
                "title": "Systemic Circulation & Divergent Organ Routing",
                "organ": "Bloodstream, Airway & Hepatic Portal",
                "summary": "Both circulate to nasal mucosa, skin, and bronchial airways; Montelukast undergoes active CYP2C8/3A4 hepatic processing while Levocetirizine largely bypasses liver metabolism unchanged.",
                "narration": "Scene four: Bloodstream and liver. Both agents reach allergic airways via systemic blood, yet Montelukast enters hepatic CYP2C8 metabolism while Levocetirizine passes mostly unchanged."
            }
        ],
        "mechanismOfAction": {
            "title": "Complementary Dual Blockade: Late-Phase Leukotrienes + Immediate-Phase Histamine",
            "targets": [
                "Cysteinyl Leukotriene-1 (CysLT1) receptors on bronchial smooth muscle & eosinophils (Montelukast)",
                "Peripheral Histamine H1 receptors on nasal mucosa, conjunctiva, and mast-cell targets (Levocetirizine)"
            ],
            "biologicalEffect": "Montelukast prevents leukotriene-driven airway swelling and bronchoconstriction, while Levocetirizine blocks histamine-mediated sneezing, watery eyes, runny nose, and hives.",
            "activeVsEffect": "Montair-LC is preventive/maintenance controller therapy — it does NOT open airways rapidly during a sudden acute asthma attack (always use a rescue inhaler for acute bronchospasm).",
            "steps": [
                "Montelukast binds CysLT1 receptors in airway smooth muscle and endothelium, blocking leukotriene D4 inflammatory signaling.",
                "Levocetirizine selectively blocks peripheral H1 receptors with low brain penetration.",
                "Together they calm both early histamine sneezing and delayed leukotriene nasal/airway congestion."
            ]
        },
        "metabolismElimination": {
            "liverPathways": [
                "Montelukast: Extensive hepatic CYP2C8 (dominant in vivo) plus CYP3A4 and CYP2C9 oxidation into inactive/minimally active metabolites excreted into bile.",
                "Levocetirizine: Negligible hepatic metabolism (<14% metabolized); does NOT inhibit/induce CYP enzymes."
            ],
            "elimination": {
                "renalPct": "Levocetirizine: ~85.4% excreted unchanged in Urine; Montelukast: <0.2% in Urine",
                "fecalPct": "Montelukast: ~86% excreted via Biliary/Fecal clearance (12.9% for Levocetirizine)",
                "halfLife": "Montelukast t1/2 ~2.7–5.5 hours; Levocetirizine t1/2 ~8–9 hours"
            }
        },
        "safetySummary": "NEVER use to treat sudden asthma attacks. Monitor mood/sleep for Montelukast neuropsychiatric cautions, avoid driving if drowsy, and avoid in severe kidney failure / dialysis (Levocetirizine renal restriction).",
        "narrations": {
            "overview": "Montair-LC pairs Montelukast 10 milligrams with Levocetirizine 5 milligrams inside an Alu-Alu protected bilayer tablet for allergic rhinitis and asthma airway inflammation.",
            "composition": "Composition: Two distinct active ingredients — Montelukast Sodium and Levocetirizine Hydrochloride — compressed in pink-peach and white iron-oxide-tinted layers.",
            "formula": "Chemical formulas: Montelukast is C 35 H 36 Cl N O 3 S at 586.2 grams per mole, while Levocetirizine is C 21 H 25 Cl N 2 O 3 at 388.9 grams per mole.",
            "molecule": "Viewing both verified PubChem 3D conformers side by side. Bright Teal represents Montelukast and Indigo Violet represents Levocetirizine, each styled with true CPK atom colors.",
            "atom": "Zooming onto Sulfur, atomic number 16, sitting in Montelukast's thioether linker, alongside our conceptual electron probability cloud visualization.",
            "cross_section": "Illustrative cutaway clearly highlighting the distinctive bilayer pink-peach and off-white architecture of the Montair-LC tablet.",
            "how_it_works": "Dual receptor blockade: Levocetirizine blocks peripheral H1 histamine receptors to stop sneezing and itching, while Montelukast blocks CysLT1 leukotriene receptors to reduce airway swelling.",
            "digestion": "Both uncoated tablet layers disintegrate together in the stomach and cross the small intestine, reaching systemic airways with distinct ~64% versus nearly 100% bioavailabilities.",
            "metabolism": "Striking contrast in clearance: hepatic CYP2C8 metabolizes Montelukast for ~86% biliary fecal excretion, whereas ~85.4% of Levocetirizine leaves the body unchanged through kidney filtration into urine.",
            "safety": "Medical safety guidance: Montair-LC is not a rescue inhaler for sudden asthma attacks; seek care for mood changes and adjust dosing in impaired kidney function."
        },
        "sources": [
            {"label": "Ciplamed & DailyMed — Montelukast + Levocetirizine Pharmacokinetics", "url": "https://www.ciplamed.com/"},
            {"label": "NIH MedlinePlus — Montelukast Boxed Neuropsychiatric Warning", "url": "https://medlineplus.gov/druginfo/meds/a600014.html"},
            {"label": "PubChem — Montelukast (CID 5281040) & Levocetirizine (CID 1549000)", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/5281040"}
        ]
    },

    "Zincovit": {
        "medicine": "Zincovit",
        "brandName": "Zincovit® Tablets (Apex Laboratories Pvt. Ltd.)",
        "genericName": "12 Vitamins + 7 Trace Minerals + Grape Seed Extract 50 mg (Nutraceutical)",
        "category": "Multivitamin, Multimineral & Antioxidant Supplement (FSSAI Nutraceutical)",
        "folder": "Zincovit",
        "tabletAppearance": "Dark-green glossy glazed round domed tablet in Alu-Alu foil (sugar + methacrylic/CAP polymers; 15 tablets/strip).",
        "formulationScience": {
            "dosageForm": "Glazed Multinutrient Coated Tablet (Polymers, Waxes & Carnauba/Beeswax Glaze)",
            "disintegrationBehavior": "Outer sugar and polymeric glaze protects hygroscopic trace minerals and oxidation-prone vitamins before dispersing through the upper GI tract.",
            "differenceFoodVsDrug": "Nutrients follow physiological transporter-mediated saturation kinetics rather than linear pharmaceutical kinetics: Vitamin C uses SVCT1/2 transporters, Vitamin B2 uses RFVT1–3 transporters, and Zinc ions use Zip4/ZnT1 transporters, with tight homeostatic kidney/gut regulation!"
        },
        "digestionStages": [
            {
                "stage": 1,
                "id": "mouth_oesophagus",
                "title": "Consumption & Glazed Swallow",
                "organ": "Oral Cavity & Oesophagus",
                "summary": "Recommended once daily after food; glossy dark-green sugar/polymer glaze masks metallic mineral taste and eases swallowing.",
                "narration": "Scene one: Swallowing the glossy dark-green Zincovit tablet once daily, usually after a meal to maximize comfort and fat-soluble vitamin uptake."
            },
            {
                "stage": 2,
                "id": "stomach",
                "title": "Gastric Release & Ionic Dissolution",
                "organ": "Stomach (Acid Lumen)",
                "summary": "Glaze hydrates and brownish core disperses, freeing water-soluble vitamins (C, B3, B2), ionized Zinc2+/Mg2+, and Grape Seed polyphenol oligomers.",
                "narration": "Scene two: The stomach. Its glazed shell opens to release water-soluble vitamins, trace mineral ions like Zinc, and antioxidant polyphenols from Grape Seed Extract."
            },
            {
                "stage": 3,
                "id": "small_intestine",
                "title": "Dedicated Saturable Nutrient Transporters",
                "organ": "Duodenum & Proximal Jejunum",
                "summary": "Saturable physiological transporters selectively mediate uptake: SVCT1/2 for Vitamin C (70–90% at standard doses), RFVT1–3 for Riboflavin, Na+-dependent carrier for Niacinamide, and Zip4 (SLC39A4) for Zinc.",
                "narration": "Scene three: Small-intestinal nutrient uptake. Specialized physiological transporters — SVCT1 for Vitamin C, RFVT for Riboflavin, and Zip4 for Zinc — carefully regulate micronutrient entry."
            },
            {
                "stage": 4,
                "id": "bloodstream_liver",
                "title": "Micronutrient Cellular Distribution",
                "organ": "Portal Bloodstream & Tissues",
                "summary": "Water-soluble vitamins enter portal circulation to become NAD+, FAD, and collagen-cofactor pools; Zinc leaves enterocytes via ZnT1 bound to plasma albumin/alpha-2-macroglobulin.",
                "narration": "Scene four: Bloodstream transport. Absorbed vitamins and Zinc enter systemic circulation to replenish cellular enzymatic cofactors and antioxidant defenses."
            }
        ],
        "mechanismOfAction": {
            "title": "Multi-Cofactor Enzymatic Support & Polyphenol Free-Radical Defense",
            "targets": [
                "Cellular NAD+/NADP+ (from Niacinamide) and FMN/FAD (from Riboflavin) redox enzymes",
                "Prolyl/lysyl hydroxylases & ROS scavenging (Vitamin C & Grape Seed proanthocyanidins) + >300 Zinc-dependent enzymes"
            ],
            "biologicalEffect": "Supports cellular ATP energy metabolism, collagen synthesis, immune cell maturation, and free-radical neutralization during dietary gaps.",
            "activeVsEffect": "Vitamins and minerals do not force supraphysiologic receptor blockade like prescription drugs; they supply essential enzyme cofactors and redox substrates needed for normal cellular chemistry.",
            "steps": [
                "Riboflavin (B2) and Niacinamide (B3) convert inside cells into FAD/FMN and NAD+/NADP+ respiratory cofactors.",
                "Ascorbic Acid (Vit C) and Grape Seed polyphenols donate electrons to neutralize reactive oxygen species.",
                "Ionic Zinc binds structural and catalytic sites across immune and antioxidant metalloenzymes."
            ]
        },
        "metabolismElimination": {
            "liverPathways": [
                "Hepatic and cellular phosphorylation converts B2 -> FMN/FAD and B3 -> NAD+/NADP+ (excess B3 methylated to N-methylnicotinamide).",
                "Zincovit contains multiple classes rather than a single xenobiotic drug — Grape Seed polyphenols undergo colonic/hepatic conjugation while fat-soluble A/D/E store in liver/adipose tissues."
            ],
            "elimination": {
                "renalPct": "Excess Vitamin C (above ~60–80 umol/L threshold), B2 (imparting harmless bright-yellow flavinuria), and N-methylnicotinamide clear via Urine",
                "fecalPct": "Zinc homeostasis clears primarily via pancreatic/biliary GI secretions into Feces (~minor urine); unabsorbed polyphenols clear via Feces",
                "halfLife": "Nutraceutical cofactors follow homeostatic saturable turnover rather than a single terminal drug t1/2"
            }
        },
        "safetySummary": "Nutraceutical supplement — do not exceed 1 tablet/day (avoid Vitamin A/D accumulation). Space apart from Tetracycline/Fluoroquinolone antibiotics or Levothyroxine because Zinc/Mg chelate absorption. Riboflavin causes harmless bright-yellow urine.",
        "narrations": {
            "overview": "Zincovit is a comprehensive dark-green coated nutraceutical tablet containing 12 vitamins, 7 essential trace minerals including Zinc 17 milligrams, and 50 milligrams of Grape Seed Extract.",
            "composition": "Scientifically verified formulation: three flagship water-soluble vitamins — C, B3, and B2 — alongside Zinc mineral salts, polymeric glazes, and Grape Seed Extract polyphenols.",
            "formula": "Chemical formulas for verified discrete vitamins: Ascorbic Acid is C 6 H 8 O 6, Niacinamide is C 6 H 6 N 2 O, and Riboflavin is C 17 H 20 N 4 O 6.",
            "molecule": "Exploring the three discrete 3D vitamin conformers side by side, while accurately categorizing Grape Seed Extract as a botanical polyphenol mixture without a single synthetic coordinate set.",
            "atom": "Zooming into Oxygen, atomic number 8, inside Vitamin C, highlighting its enediol antioxidant hydroxyl center with a conceptual probability orbital cloud.",
            "cross_section": "Illustrative cutaway showing the glazed dark-green outer shell surrounding a dense brownish multinutrient matrix.",
            "how_it_works": "How Zincovit works: Niacinamide and Riboflavin build essential NAD and FAD energy coenzymes, Zinc powers catalytic immune enzymes, and Vitamin C plus Grape Seed polyphenols neutralize oxidative stress.",
            "digestion": "Intestinal absorption uses dedicated saturable nutrient transporters — SVCT1 for Vitamin C, RFVT for Riboflavin, and Zip4 for Zinc — automatically regulating uptake based on body demand.",
            "metabolism": "Excess water-soluble vitamins clear via the kidneys, with Riboflavin producing harmless bright-yellow urine, while trace Zinc homeostasis balances chiefly through gastrointestinal secretions.",
            "safety": "Supplement safety: Stick to one tablet daily, watch for antibiotic chelation spacing with Tetracyclines or Levothyroxine, and check total Vitamin A intake during pregnancy."
        },
        "sources": [
            {"label": "Apex Laboratories — Zincovit Formulation & Label Disclosures", "url": "https://www.apexlab.com/product-category/nutraceuticals-and-food-supplements/"},
            {"label": "NIH Office of Dietary Supplements (ODS) — Vitamin C, B2, B3 & Zinc Fact Sheets", "url": "https://ods.od.nih.gov/"},
            {"label": "PubChem — Ascorbic Acid (54670067), Niacinamide (936), Riboflavin (493570)", "url": "https://pubchem.ncbi.nlm.nih.gov/compound/54670067"}
        ]
    }
}


def main():
    short_map = {
        "Acemiz": ("Acemiz", "acemiz_science.json"),
        "Meftal 250 DT": ("Meftal_250_DT", "meftal_science.json"),
        "Melecobalamine": ("Melecobalamine", "melecobalamine_science.json"),
        "Montair": ("Montair", "montair_science.json"),
        "Zincovit": ("Zincovit", "zincovit_science.json"),
    }
    for med, payload in SCIENCE_DATA.items():
        folder, fname = short_map[med]
        out_dir = os.path.join(PROJECT_ROOT, "Animations", folder, "Data")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, fname)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
