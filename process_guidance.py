"""Curated investigation prompts for blade manufacture, not plant standards or confirmed causes.

Profiles are application-owned, independent of user observations and saved CAPAs.
All checks are conditional on the actual equipment, route and approved specifications.
"""
import json

from defect_catalog import (
    PROCESS_STAGES, PROBLEM_TYPES, EDGE, SHAVE, BURR, YIELD, HARDNESS,
    DIMENSION, GRINDING, COATING, SURFACE_PROCESS, CORROSION, MARKING,
    INSPECTION, WRAPPING, PACKAGING, STEEL, EQUIPMENT, METHOD, MEASUREMENT,
    SCRAP, COMPLAINT, OTHER,
)
from rca_core import SIX_M, SYSTEM_PROMPT


def _profile(*checks):
    return dict(zip(SIX_M, checks, strict=True))


# In the same 6M order for each process: people, equipment, input material,
# methods, measurement and environment. These are checks, not fault findings.
PROFILES = {
    PROCESS_STAGES[0]: _profile(
        "Check incoming-inspection sampling, material identification and handover training.",
        "Inspect coil handling equipment and receiving/inspection fixtures for damage.",
        "Compare steel grade, supplier certificates, coil condition and lot identity with the purchase specification.",
        "Review receiving criteria, quarantine/release records, storage and FIFO.",
        "Check thickness/width measuring equipment, sampling locations and calibration; compare certificates with inspection.",
        "Inspect storage moisture, contamination, packaging damage and handling exposure."
    ),
    PROCESS_STAGES[1]: _profile(
        "Verify knife setup, strip threading and changeover instructions with the operator.",
        "Inspect slitting knife condition, alignment, spacers, guide rollers and tension control.",
        "Compare coil thickness, surface condition, camber and material lot.",
        "Review approved knife clearance, overlap, line speed, tension and setup records.",
        "Measure slit width, burr and camber at representative positions; verify gauge suitability.",
        "Check lubrication, debris, cleanliness and handling/storage conditions."
    ),
    PROCESS_STAGES[2]: _profile(
        "Check first-piece approval, die-change training and abnormality reporting.",
        "Inspect punch and die wear, clearance, alignment, strip feed and ejector condition.",
        "Compare strip thickness, steel lot, hardness/condition and surface defects.",
        "Review approved feed pitch, press setup, lubrication and changeover history.",
        "Compare burr height, hole position, blade dimensions and count/weight records against approved criteria.",
        "Check foreign particles, lubricant contamination, handling and relevant press-area conditions."
    ),
    PROCESS_STAGES[3]: _profile(
        "Verify loading, chemical handling and rinse/cleaning checks with the operator.",
        "Inspect wash tanks, pumps, filters, agitation, spray nozzles and drying equipment as applicable.",
        "Check incoming oil/residue burden, cleaning-agent condition and rinse-water quality.",
        "Review approved cleaning concentration, temperature, contact time, rinse and drying sequence.",
        "Check concentration/temperature instruments, residue inspection method and water-quality records.",
        "Inspect airborne contamination, wet storage, humidity and time between cleaning and next process."
    ),
    PROCESS_STAGES[4]: _profile(
        "Verify recipe selection, line setup, recording frequency and response to alarms.",
        "Check furnace zones, temperature sensors, strip transport, cooling/quench and chilled-water flow where fitted.",
        "Compare steel grade, thickness, incoming condition and heat/coil identity.",
        "Review approved heating/soaking, line speed, cooling and tempering parameters; compare trends before and after the defect.",
        "Verify hardness tester calibration, test load, sample preparation/location and repeatability; compare hardness and relevant microstructure records.",
        "Check cooling-water condition, supply temperature, furnace atmosphere and ambient effects where relevant."
    ),
    PROCESS_STAGES[5]: _profile(
        "Verify bath preparation, loading and operator response to process deviations.",
        "Inspect power supply, electrical contacts, agitation, filtration and tank fixtures.",
        "Check bath chemistry, incoming surface cleanliness, consumable identity and contamination.",
        "Review approved current density, temperature, time, solution composition and pretreatment.",
        "Check coating thickness/adhesion method, bath analysis, electrical readings and instrument calibration.",
        "Inspect dust, bath contamination, ventilation and water-quality variations."
    ),
    PROCESS_STAGES[6]: _profile(
        "Verify artwork/brand selection, batch checks and changeover approval.",
        "Inspect printing plates/heads, rollers, alignment, pressure and drying equipment.",
        "Compare ink/lacquer, viscosity, substrate cleanliness, material identity and shelf life.",
        "Review approved ink settings, registration, drying/curing conditions and first-piece checks.",
        "Verify legibility, registration and adhesion inspection method against approved reference samples.",
        "Check dust, temperature, humidity, ventilation and handling before ink is set."
    ),
    PROCESS_STAGES[7]: _profile(
        "Verify inspector qualification, defect classification and segregation/release decision.",
        "Check strip qualifying equipment, fixtures, illumination, transport and rejection controls.",
        "Compare strip lot, surface condition, geometry and upstream nonconformities.",
        "Review sampling frequency, inspection sequence, acceptance criteria and traceability.",
        "Perform comparative gauge/inspector checks with known reference samples; review actual inspection records.",
        "Check vibration, lighting, cleanliness and storage between operations."
    ),
    PROCESS_STAGES[8]: _profile(
        "Verify wheel selection, dressing and setup instructions with the operator.",
        "Inspect grinding wheel condition, dressing system, spindle runout, alignment, guides and coolant delivery.",
        "Compare steel hardness, strip geometry, initial edge condition and abrasive wheel identity.",
        "Review approved wheel speed, feed, depth, dressing interval and coolant conditions.",
        "Compare bevel geometry, grinding marks, cut force or edge condition using suitable inspection methods.",
        "Check coolant contamination, temperature variation, vibration and debris."
    ),
    PROCESS_STAGES[9]: _profile(
        "Verify honing setup, dressing practice, inspection frequency and abnormality response.",
        "Inspect honing wheels, wheel dressing, spindle runout, alignment, guides and coolant/oil supply.",
        "Compare incoming rough-ground edge, steel hardness and abrasive/consumable condition.",
        "Review approved feed, wheel speeds, pressure or engagement, dressing interval and coolant/oil settings.",
        "Compare edge microscopy, bevel geometry and cutting-force results; verify instrument calibration and sampling.",
        "Check honing oil cleanliness, temperature, vibration and foreign particles."
    ),
    PROCESS_STAGES[10]: _profile(
        "Verify blade handling, cleaning sequence and protection of the cutting edge.",
        "Inspect cleaning equipment, rollers/fixtures, filters and drying system for damage/residue.",
        "Check incoming oil/particles, cleaning media, water quality and edge condition.",
        "Review approved cleaning method, contact time, handling and transfer to coating.",
        "Compare edge cleanliness and damage inspection before/after cleaning with suitable magnification.",
        "Check airborne particles, condensation, drying conditions and exposure during waiting."
    ),
    PROCESS_STAGES[11]: _profile(
        "Verify target/recipe selection, blade loading, vacuum checks and alarm response.",
        "Review chamber vacuum, leak checks, target condition, power supply and fixture/positioning condition.",
        "Check approved target/coating material identity, gas purity and blade-edge cleanliness.",
        "Compare approved deposition recipe, pressure, power, duration, loading and pretreatment.",
        "Review coating thickness/coverage or applicable acceptance test, vacuum/power logs and cutting performance.",
        "Check chamber contamination, gas/water supply stability, dust and substrate handling."
    ),
    PROCESS_STAGES[12]: _profile(
        "Verify polymer preparation, recipe identification, loading and spray checks.",
        "Inspect spray nozzles, pumps, pressure control, fixture position and coating equipment.",
        "Check approved polymer dispersion, concentration, lot/shelf life and blade-edge cleanliness.",
        "Review approved mixing, spray pressure/flow, distance, passes and coating-to-curing sequence.",
        "Compare coating coverage, adhesion and cutting-force checks using approved methods; verify process instruments.",
        "Check dust, ventilation, air quality, temperature and drying conditions."
    ),
    PROCESS_STAGES[13]: _profile(
        "Verify cure recipe, loading pattern, monitoring practice and response to alarms.",
        "Inspect furnace/oven zones, sensors, conveyor speed and temperature uniformity.",
        "Compare incoming polymer coating amount/condition, material lot and blade substrate.",
        "Review approved time-temperature profile, dwell, loading and cooling sequence; compare actual trends.",
        "Verify temperature recording/calibration, coating adhesion/appearance and relevant cutting-force tests.",
        "Check oven atmosphere, airflow, contamination and post-cure handling."
    ),
    PROCESS_STAGES[14]: _profile(
        "Verify inspector/tester training, defect criteria and repeat/reject decisions.",
        "Check optical inspection equipment, microscope, fixtures and cutting-force/test equipment as applicable.",
        "Compare sample identity, upstream process history, coating and edge condition.",
        "Review sampling, test sequence, reference criteria, release checks and disposition records.",
        "Check calibration, reference samples, repeatability/reproducibility and compare inspection with performance results.",
        "Check lighting, vibration, test media condition, temperature and sample-handling conditions."
    ),
    PROCESS_STAGES[15]: _profile(
        "Verify wrapper/brand changeover, loading, first-pack approval and jam response.",
        "Inspect feed rollers, guides, tuckers, cutter/sealer, dispenser mechanisms and sensor timing.",
        "Compare wrapper dimensions, stiffness, gloss/slip/friction, print quality, dispenser and blade lots.",
        "Review approved feed tension, alignment, timing, speed, oiling and setup/check frequency.",
        "Measure wrapper dimensions, feed/slip behaviour, tuck quality, count and scrap by lot/machine.",
        "Check paper conditioning, humidity, dust, static and oil/handling contamination if relevant."
    ),
    PROCESS_STAGES[16]: _profile(
        "Verify brand/lot changeover, pack count, label approval and segregation.",
        "Inspect cellophane feed, sealing jaws, temperature control, knives, carton guides and sensors.",
        "Check film thickness/condition, carton dimensions/board quality, labels and supplied packing material lots.",
        "Review approved sealing temperature/time/pressure, feeding, pack configuration and changeover procedure.",
        "Check seal integrity, pack dimensions, code legibility and count against approved samples/specification.",
        "Check humidity, static, dust, material conditioning and handling/storage damage."
    ),
    PROCESS_STAGES[17]: _profile(
        "Verify stock handling, picking, dispatch checks and stock rotation training.",
        "Inspect racks, pallets, handling equipment and vehicle loading/protection.",
        "Check packing integrity, batch identification, protective oil and shipment condition where applicable.",
        "Review approved stacking, FIFO/FEFO where used, release, transport and traceability procedures.",
        "Compare dispatch counts, release checks, damage inspections and stock reconciliation records.",
        "Check warehouse moisture/temperature, transit exposure, pests, dust and handling impacts."
    ),
    PROCESS_STAGES[18]: _profile(
        "Check responsibility, competency, information handover and deviation response.",
        "Identify actual equipment/tools used and review condition, maintenance and alarms.",
        "Identify input/consumable lots and compare them with approved requirements.",
        "Compare actual work sequence and settings with the applicable procedure.",
        "Confirm the measurement method, calibration, sample identity and acceptance criteria.",
        "Check relevant working conditions, contamination, utilities and storage/handling."
    ),
}

# Category overlay focuses the investigation without claiming the detection process
# caused the problem. Applicable upstream causes should remain separate candidates.
CATEGORY_FOCUS = {
    EDGE: "Compare edge microscopy at affected/unaffected positions, upstream edge condition, geometry and cutting-force results; distinguish edge damage from coating-related performance.",
    SHAVE: "Compare initial cutting force and shaving-performance records with edge geometry, coating coverage and applicable test method; distinguish the test system from product variation.",
    BURR: "Measure burr/edge condition and hole formation at representative positions; compare tool condition, strip feed and affected/unaffected samples.",
    YIELD: "Reconcile counted blades, verified net strip mass, reject/scrap quantities and lot records; distinguish counting or weighing discrepancies from actual material loss.",
    HARDNESS: "Compare hardness at representative strip positions with approved range and relevant thermal/steel history; validate tester method and repeatability first.",
    DIMENSION: "Compare actual part/strip dimensions and flatness at representative positions; verify fixture/gauge bias and upstream geometry.",
    GRINDING: "Compare edge profile, grinding marks and affected/unaffected microscopy with wheel dressing, alignment and process history.",
    COATING: "Compare coating coverage/thickness/adhesion with approved criteria and surface preparation, material identity and exposure records as applicable.",
    SURFACE_PROCESS: "Review the applicable sputtering/polymer/sintering records and approved recipe; compare relevant coating, edge and performance tests.",
    CORROSION: "Verify appearance and distribution with suitable inspection; compare surface preparation, protection, moisture exposure and handling history.",
    MARKING: "Compare actual brand, batch code, artwork or traceability record with approved reference and changeover records.",
    INSPECTION: "Recheck the original sample with a validated method, reference sample and acceptance criteria; distinguish product defect from testing/release error.",
    WRAPPING: "Compare wrapper friction/slip, dimensions and condition with feed/tuck settings, machine/lot scrap history and an approved comparison material.",
    PACKAGING: "Compare film/carton/pack condition, seal integrity, count and identification with approved packing references and machine/material lot records.",
    STEEL: "Compare heat/coil traceability, material certificates and independent receiving or in-process tests with the purchase/steel specification.",
    EQUIPMENT: "Review alarms, breakdown history, maintenance and actual equipment condition; use safe inspection and controlled trials to distinguish failure modes.",
    METHOD: "Compare actual sequence/settings, change history and approved SOP/recipe; verify that the approved method is capable before blaming compliance.",
    MEASUREMENT: "Check calibration, sample preparation, reference standards, repeatability/reproducibility and independent comparison; distinguish measurement error from product variation.",
    SCRAP: "Reconcile physical scrap/rework, production and input/output records by machine/lot; compare the defect distribution and identify the stage of generation.",
    COMPLAINT: "Confirm the reported symptom, product/batch traceability and retained comparison samples; inspect upstream history and distinguish verified complaint facts from assumptions.",
    OTHER: "Define the observable nonconformity, applicable requirement and affected scope; compare affected and unaffected conditions before selecting tests.",
}


def investigation_guide(stage, category):
    """Return a copy of the appropriate 6M guide and defect-category evidence focus."""
    profile = PROFILES.get(stage, PROFILES[PROCESS_STAGES[-1]])
    focus = CATEGORY_FOCUS.get(category, CATEGORY_FOCUS[OTHER])
    return {"checks": dict(profile), "focus": focus}


def investigation_messages(meta):
    """Build a trusted technical guide and separate case data for AI generation.

    No case reference or user text goes in the privileged system message.
    Profiles are checks to consider, not evidence, process standards or asserted
    causes. The actual observed symptom in the defect text takes priority.
    """
    guide = investigation_guide(meta["stage"], meta["problem_type"])
    check_lines = "\n".join(f"- {key}: {guide['checks'][key]}" for key in SIX_M)
    system = (
        SYSTEM_PROMPT.strip()
        + "\n\nPROCESS-SPECIFIC 6M INVESTIGATION GUIDE (reference checks, NOT observed facts):\n"
        + check_lines
        + "\nDEFECT-CATEGORY EVIDENCE FOCUS:\n" + guide["focus"]
        + "\nUse these prompts selectively for the actual process, symptom and supplied evidence. "
        "Do not assume all listed machines, materials or tests are present. Only propose an upstream cause "
        "when it can plausibly explain the detected defect; distinguish detection from origin. "
        "For each relevant hypothesis propose a discriminating check and the record or comparison needed; "
        "prioritize checks in evidence_to_check that can rule candidates in or out. "
        "If a category has no credible candidate, state what to check or why it may not apply rather than inventing one. "
        "Keep 5 Whys conditional when evidence is incomplete; do not blame operators without evidence. "
        "Recommend comparison against the actual approved plant specification, not invented numeric limits. "
        "Never treat the guide itself as evidence or confirmed findings."
    )
    user = json.dumps({
        "manufacturing_stage": meta["stage"],
        "problem_category": meta["problem_type"],
        "severity": meta["severity"],
        "defect_description": meta["defect"],
        "actual_observations": meta["observations"],
    }, ensure_ascii=False)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
