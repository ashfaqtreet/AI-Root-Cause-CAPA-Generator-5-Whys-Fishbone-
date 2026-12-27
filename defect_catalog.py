"""Process-specific defect taxonomy used by the sidebar and investigation form."""

PROCESS_STAGES = [
    "Raw Steel Receipt & Incoming Inspection",
    "Slitting / Coil Preparation",
    "Stamping & Perforation",
    "Deburring, Washing & Cleaning",
    "Heat Treatment & Hardening",
    "Electroplating",
    "Printing / Marking",
    "Strip Qualifying & In-process Inspection",
    "Rough Grinding",
    "Finish Grinding & Honing",
    "Edge Cleaning / Preparation",
    "Sputtering (Cr/Pt Coating)",
    "PTFE Polymer Coating",
    "Sintering / Curing",
    "Final Optical Inspection & Performance Testing",
    "Blade Wrapping / Dispenser Loading",
    "Cellophane / Cartoning / Packing",
    "Finished Goods Storage & Dispatch",
    "Other / Support Process",
]

PROBLEM_TYPES = [
    "Cutting edge / sharpness / micro-chipping",
    "Shaving smoothness / high initial cutting force",
    "Burr / punching / perforation defect",
    "Punching count / blades per kg / yield variation",
    "Hardness / heat-treatment variation",
    "Flatness / camber / dimensional variation",
    "Grinding / honing marks or geometry variation",
    "Coating thickness / adhesion / coverage",
    "Sputtering / PTFE / sintering defect",
    "Corrosion / rust / staining",
    "Printing / marking / traceability issue",
    "Final inspection / test failure",
    "Wrapping / dispenser / one-tuck issue",
    "Packaging / cellophane / carton defect",
    "Raw material / steel quality issue",
    "Machine breakdown / tooling / die wear",
    "Process control / SOP / parameter deviation",
    "Measurement / gauge / laboratory issue",
    "Scrap / rework / material loss",
    "Customer complaint / field failure",
    "Other (describe below)",
]


# Stable category aliases; the original category strings are retained in saved CAPAs.
(
    EDGE, SHAVE, BURR, YIELD, HARDNESS, DIMENSION, GRINDING, COATING,
    SURFACE_PROCESS, CORROSION, MARKING, INSPECTION, WRAPPING, PACKAGING,
    STEEL, EQUIPMENT, METHOD, MEASUREMENT, SCRAP, COMPLAINT, OTHER,
) = PROBLEM_TYPES

MANUAL_DEFECT = "Enter my own defect description"

# Specific symptom choices, not assertions of confirmed root causes. Additional
# categories remain available for atypical/cross-operation investigations.
STAGE_CATALOG = {
    PROCESS_STAGES[0]: {
        STEEL: ("Incoming steel surface scratches / pits", "Steel grade or strip condition differs from purchase specification", "Incoming coil weight or identification discrepancy"),
        DIMENSION: ("Strip thickness outside specification", "Strip width or flatness outside specification"),
        CORROSION: ("Rust or staining on incoming steel coil",),
        INSPECTION: ("Incoming material inspection does not meet acceptance criteria",),
        MARKING: ("Material certificate or coil identification mismatch",),
    },
    PROCESS_STAGES[1]: {
        DIMENSION: ("Slit strip width outside specification", "Excessive slit strip camber / waviness"),
        BURR: ("Slit edge burr or rough edge",),
        STEEL: ("Surface scratch or handling damage on slit strip",),
        EQUIPMENT: ("Slitting knife wear or damage observed",),
    },
    PROCESS_STAGES[2]: {
        BURR: ("Excessive punching burr", "Incomplete perforation / hole formation", "Misaligned punched holes"),
        YIELD: ("Blade count per kilogram below expected value", "Abnormal punching scrap / strip utilization"),
        DIMENSION: ("Blade blank dimensions outside specification", "Stamping deformation or camber"),
        EQUIPMENT: ("Punch or die wear / damage observed",),
    },
    PROCESS_STAGES[3]: {
        CORROSION: ("Staining after washing / degreasing", "Rust spots following cleaning"),
        BURR: ("Residual burr after deburring",),
        STEEL: ("Oil, dirt or residue remaining on blade surface",),
        COATING: ("Surface contamination before subsequent coating",),
    },
    PROCESS_STAGES[4]: {
        HARDNESS: ("Hardness below specification", "Hardness above specification", "Non-uniform hardness across blade strip"),
        DIMENSION: ("Distortion or warpage after heat treatment", "Strip camber after hardening"),
        CORROSION: ("Oxidation or discoloration after heat treatment",),
        EDGE: ("Brittleness or edge micro-chipping after hardening",),
    },
    PROCESS_STAGES[5]: {
        COATING: ("Electroplated layer thickness outside specification", "Uneven plating or poor adhesion", "Bare spot / blister in plating"),
        CORROSION: ("Corrosion or staining after plating",),
        STEEL: ("Surface contamination before plating",),
    },
    PROCESS_STAGES[6]: {
        MARKING: ("Smudged or illegible blade marking", "Missing or incorrect brand / batch marking", "Printing registration or alignment error"),
        COATING: ("Ink or lacquer adhesion failure", "Uneven printing / lacquer coverage"),
        CORROSION: ("Staining after printing or lacquering",),
    },
    PROCESS_STAGES[7]: {
        INSPECTION: ("Strip qualifying inspection failure", "Defective strip accepted or acceptable strip rejected"),
        DIMENSION: ("Strip flatness / camber outside specification",),
        HARDNESS: ("Strip hardness check fails specification",),
        BURR: ("Residual burr or perforation defect detected during qualifying",),
        MARKING: ("Strip traceability identification missing",),
    },
    PROCESS_STAGES[8]: {
        GRINDING: ("Uneven rough grinding bevel", "Grinding marks / scratches on blade edge", "Edge geometry outside specification"),
        EDGE: ("Chipping or damaged edge after rough grinding",),
        DIMENSION: ("Grinding-related thickness or profile variation",),
        SHAVE: ("Excessive cutting force during rough-ground edge check",),
    },
    PROCESS_STAGES[9]: {
        EDGE: ("Micro-chipping on cutting edge", "Dull or damaged cutting edge", "Non-uniform sharpness along edge"),
        SHAVE: ("High initial cutting force", "Poor shaving smoothness"),
        GRINDING: ("Uneven final honing bevel", "Honing marks or edge geometry variation"),
        DIMENSION: ("Final edge profile outside specification",),
    },
    PROCESS_STAGES[10]: {
        STEEL: ("Residual honing oil or contaminants on cutting edge", "Foreign particles on cleaned blade"),
        CORROSION: ("Rust or staining after edge cleaning",),
        EDGE: ("Damage to cutting edge during cleaning or handling",),
        COATING: ("Surface preparation fails coating cleanliness requirement",),
    },
    PROCESS_STAGES[11]: {
        COATING: ("Sputtered coating thickness outside specification", "Uneven coating coverage on edge", "Poor coating adhesion"),
        SURFACE_PROCESS: ("Sputtered layer discontinuity", "Coating appearance abnormal after sputtering"),
        SHAVE: ("Cutting-force degradation after sputtering",),
        CORROSION: ("Corrosion or staining following sputtering",),
    },
    PROCESS_STAGES[12]: {
        SURFACE_PROCESS: ("PTFE coating non-uniformity", "Incomplete PTFE coverage", "Excessive polymer build-up on cutting edge"),
        COATING: ("Poor polymer adhesion", "Polymer coating thickness variation"),
        SHAVE: ("High initial cutting force after PTFE coating", "Poor shaving smoothness after coating"),
        STEEL: ("Contamination in coating preparation or on blade surface",),
    },
    PROCESS_STAGES[13]: {
        SURFACE_PROCESS: ("PTFE curing / sintering variation", "Undercured or discolored polymer coating"),
        COATING: ("Loss of polymer adhesion after curing", "Non-uniform coating after sintering"),
        SHAVE: ("Cutting force outside specification after sintering",),
        HARDNESS: ("Hardness variation detected after thermal processing",),
    },
    PROCESS_STAGES[14]: {
        INSPECTION: ("Final optical inspection rejection", "Performance test fails acceptance criteria", "Mismatch between inspection findings and release status"),
        EDGE: ("Micro-chipping / edge damage detected at final inspection", "Sharpness outside specification"),
        SHAVE: ("High initial cutting force at performance testing", "Shave-test smoothness below acceptance criteria"),
        COATING: ("Coating defect detected in final inspection",),
        CORROSION: ("Rust or discoloration detected at final inspection",),
        DIMENSION: ("Blade dimension or flatness outside specification",),
        HARDNESS: ("Final hardness check fails specification",),
    },
    PROCESS_STAGES[15]: {
        WRAPPING: ("Blade wrapper slipping / misfeeding", "One-tuck or incomplete wrapping defect", "Dispenser loading error / incorrect blade count"),
        PACKAGING: ("Wrapper tear, damage or incorrect wrapper",),
        MARKING: ("Wrong brand or print on wrapper / dispenser",),
        EDGE: ("Blade edge damage during wrapping or handling",),
        CORROSION: ("Oiling or rust protection issue during wrapping",),
    },
    PROCESS_STAGES[16]: {
        PACKAGING: ("Cellophane sealing defect", "Damaged or poorly formed carton", "Incorrect pack quantity or damaged packing"),
        MARKING: ("Wrong batch/brand label on carton", "Incorrect or unreadable pack coding"),
        WRAPPING: ("Dispenser or wrapper defect found during packing",),
    },
    PROCESS_STAGES[17]: {
        PACKAGING: ("Finished goods package damaged in storage / dispatch", "Incorrect dispatch quantity or pack configuration"),
        MARKING: ("Finished goods batch traceability / dispatch identification mismatch",),
        CORROSION: ("Rust or staining in finished goods storage",),
        COMPLAINT: ("Customer reports damaged or incorrect shipment",),
        INSPECTION: ("Finished goods release or dispatch verification failure",),
    },
    PROCESS_STAGES[18]: {},
}

COMMON_SUGGESTIONS = {
    EDGE: ("Cutting edge micro-chipping", "Sharpness outside specification"),
    SHAVE: ("High initial cutting force", "Shaving smoothness below acceptance criteria"),
    BURR: ("Excessive burr", "Incomplete or misaligned perforation"),
    YIELD: ("Blade count per kilogram below expectation", "Yield or material utilization outside target"),
    HARDNESS: ("Hardness below specification", "Hardness above specification", "Non-uniform hardness"),
    DIMENSION: ("Dimension outside specification", "Flatness or camber outside specification"),
    GRINDING: ("Grinding / honing marks", "Edge geometry outside specification"),
    COATING: ("Non-uniform coating thickness", "Poor coating adhesion or coverage"),
    SURFACE_PROCESS: ("Coating process or sintering result outside specification",),
    CORROSION: ("Surface rust or staining", "Abnormal discoloration"),
    MARKING: ("Missing or incorrect marking", "Traceability discrepancy"),
    INSPECTION: ("Inspection result outside acceptance criteria", "Inspection/release discrepancy"),
    WRAPPING: ("Wrapper slipping or misfeeding", "Dispenser or one-tuck defect"),
    PACKAGING: ("Packing material or sealing defect", "Pack quantity mismatch"),
    STEEL: ("Raw steel surface or material quality issue", "Input material does not meet specification"),
    EQUIPMENT: ("Unexpected equipment stoppage", "Tooling wear or damage observed"),
    METHOD: ("Process parameter outside approved limits", "SOP or setup deviation"),
    MEASUREMENT: ("Measurement results inconsistent", "Gauge / calibration discrepancy"),
    SCRAP: ("Scrap or rework rate above target", "Unexplained material loss"),
    COMPLAINT: ("Customer-reported product nonconformity", "Repeat customer complaint"),
    OTHER: (),
}

COMMON_CATEGORIES = (EQUIPMENT, METHOD, MEASUREMENT, SCRAP, COMPLAINT, OTHER)


def category_options(stage, include_all=False):
    """Return relevant categories first, shared categories next; allow cross-process override."""
    specific = tuple(STAGE_CATALOG.get(stage, {}))
    common = tuple(category for category in COMMON_CATEGORIES if category not in specific)
    ordered = specific + common
    if include_all or stage == PROCESS_STAGES[-1]:
        ordered += tuple(category for category in PROBLEM_TYPES if category not in ordered)
    return list(ordered)


def matching_defects(stage, category):
    """Specific symptom names for this process/category; cross-process choices use generic symptoms."""
    return list(STAGE_CATALOG.get(stage, {}).get(category, COMMON_SUGGESTIONS.get(category, ())))


def make_defect_template(stage, category, symptom, illustrative=False):
    """Produce an editable starting statement; never invent actual findings or quantities."""
    if illustrative:
        return (
            f"Illustrative example — not actual plant data.\n"
            f"Process: {stage}\nProblem category: {category}\n"
            f"Example defect: {symptom}\n"
            "Record the actual observation, applicable specification, affected quantity and batch before using a real case."
        )
    return (
        f"Process: {stage}\nProblem category: {category}\n"
        f"Observed defect: {symptom}\n"
        "Actual observation / measurement: [enter actual finding]\n"
        "Specification or expected condition: [enter requirement]\n"
        "Affected batch, machine, date and quantity: [enter actual details]"
    )
