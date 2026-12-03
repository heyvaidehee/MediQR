"""alerts.py - the rule-based safety checks (the main computational feature).

Three kinds of checks:
    1. Drug-allergy conflict  : is a prescribed medicine unsafe for this patient?
    2. Abnormal lab results   : is the latest value outside the normal range?
    3. Repeated conditions    : same diagnosis again and again (pattern).
"""

from datetime import timedelta

# Allergy name -> medicines that belong to the same family
ALLERGY_FAMILIES = {
    "penicillin": ["penicillin", "amoxicillin", "ampicillin", "cloxacillin"],
    "sulfa": ["sulfamethoxazole", "cotrimoxazole", "sulfadiazine"],
    "aspirin": ["aspirin", "ecosprin"],
    "ibuprofen": ["ibuprofen", "brufen"],
}

# Lab test (lower case) -> (lowest normal, highest normal, unit)
LAB_RANGES = {
    "hemoglobin": (12.0, 17.5, "g/dL"),
    "fasting glucose": (70.0, 100.0, "mg/dL"),
    "creatinine": (0.6, 1.3, "mg/dL"),
    "total cholesterol": (0.0, 200.0, "mg/dL"),
    "systolic bp": (90.0, 120.0, "mmHg"),
}

LAB_NAMES = ["Hemoglobin", "Fasting Glucose", "Creatinine", "Total Cholesterol", "Systolic BP"]

PATTERN_WINDOW_DAYS = 180
PATTERN_MIN_VISITS = 3


# ---------------------------------------------------------------- 1. allergies
def check_drug_allergies(allergies, medicines):
    """Return a list of warning strings (empty list = no conflict)."""
    warnings = []
    for medicine in medicines:
        med = medicine.lower()
        for allergy in allergies:
            family = ALLERGY_FAMILIES.get(allergy.lower(), [allergy.lower()])
            for drug in family:
                if drug in med:
                    warnings.append(f"ALLERGY: '{medicine}' may trigger the patient's "
                                    f"{allergy} allergy.")
                    break
    return warnings


# ---------------------------------------------------------------- 2. lab values
def flag_lab(test, value):
    """Return 'LOW', 'HIGH', 'NORMAL' or 'UNKNOWN' (no range stored for this test)."""
    rule = LAB_RANGES.get(test.strip().lower())
    if rule is None:
        return "UNKNOWN"
    low, high, _ = rule
    if value < low:
        return "LOW"
    if value > high:
        return "HIGH"
    return "NORMAL"


def clean_test_name(text):
    """Nice spelling for known tests ('systolic bp' -> 'Systolic BP'), else Title Case."""
    for name in LAB_NAMES:
        if name.lower() == text.strip().lower():
            return name
    return text.strip().title()


def latest_labs(labs):
    """Keep only the most recent result of each test: {test (lower): lab}."""
    newest = {}
    for lab in labs:
        key = lab["test"].lower()
        if key not in newest or lab["date"] > newest[key]["date"]:
            newest[key] = lab
    return newest


# ---------------------------------------------------------------- 3. patterns
def repeated_conditions(visits, today):
    """Diagnoses that appear PATTERN_MIN_VISITS or more times in the window.

    Returns a list of (diagnosis, count), most frequent first.
    """
    start = today - timedelta(days=PATTERN_WINDOW_DAYS)
    counts = {}
    names = {}
    for visit in visits:
        if visit["date"] >= start:
            key = visit["diagnosis"].lower()
            counts[key] = counts.get(key, 0) + 1
            names[key] = visit["diagnosis"]
    found = [(names[k], c) for k, c in counts.items() if c >= PATTERN_MIN_VISITS]
    found.sort(key=lambda item: (-item[1], item[0]))
    return found


# ---------------------------------------------------------------- combined
def patient_alerts(visits, labs, today):
    """All lab and pattern alerts for one patient as a list of strings."""
    alerts = []
    for lab in latest_labs(labs).values():
        flag = flag_lab(lab["test"], lab["value"])
        if flag in ("LOW", "HIGH"):
            alerts.append(f"LAB: {lab['test']} = {lab['value']:g} {lab['unit']} ({flag}) "
                          f"on {lab['date']}")
    for diagnosis, count in repeated_conditions(visits, today):
        alerts.append(f"PATTERN: '{diagnosis}' recorded {count} times in the last "
                      f"{PATTERN_WINDOW_DAYS} days.")
    return alerts
