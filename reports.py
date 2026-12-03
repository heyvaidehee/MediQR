"""reports.py - turns patient data into readable text. Changes no data."""

import alerts
from storage import age_on


def basic_view_text(patient, today):
    """What a receptionist may see: identity only, no medical details."""
    return "\n".join([
        f"Patient ID : {patient['patient_id']}",
        f"Name       : {patient['name']}",
        f"Age/Gender : {age_on(patient['dob'], today)} / {patient['gender']}",
        f"Phone      : {patient['phone']}",
        "(Medical details are visible to doctors only.)",
    ])


def full_record_text(patient, visits, labs, today):
    """Complete record for a doctor: profile, alerts, visits, labs."""
    allergies = ", ".join(patient["allergies"]) if patient["allergies"] else "None recorded"
    lines = [
        "=" * 60,
        f"Patient ID  : {patient['patient_id']}",
        f"Name        : {patient['name']}",
        f"Age/Gender  : {age_on(patient['dob'], today)} / {patient['gender']}",
        f"Blood group : {patient['blood_group']}      Phone: {patient['phone']}",
        f"ALLERGIES   : {allergies}",
        "=" * 60,
    ]
    found = alerts.patient_alerts(visits, labs, today)
    lines.append("ALERTS")
    lines += ["  ! " + a for a in found] if found else ["  None"]

    lines += ["", "VISIT HISTORY (newest first)"]
    if visits:
        for v in sorted(visits, key=lambda item: item["date"], reverse=True):
            meds = ", ".join(v["medicines"]) if v["medicines"] else "-"
            lines.append(f"  {v['date']}  {v['diagnosis']:<18} {v['hospital']} ({v['doctor']})")
            lines.append(f"              Medicines: {meds}")
            if v["notes"]:
                lines.append(f"              Notes: {v['notes']}")
    else:
        lines.append("  No visits recorded.")

    lines += ["", "LAB RESULTS (newest first)"]
    if labs:
        for lab in sorted(labs, key=lambda item: item["date"], reverse=True):
            flag = alerts.flag_lab(lab["test"], lab["value"])
            lines.append(f"  {lab['date']}  {lab['test']:<18} {lab['value']:g} {lab['unit']:<7} {flag}")
    else:
        lines.append("  No lab results recorded.")
    return "\n".join(lines)


def patient_list_text(patients, today):
    if not patients:
        return "No matching patients."
    lines = [f"{'ID':<11}{'Name':<22}{'Age':<5}Gender", "-" * 46]
    for p in patients:
        lines.append(f"{p['patient_id']:<11}{p['name']:<22}{age_on(p['dob'], today):<5}{p['gender']}")
    return "\n".join(lines)


def access_log_text(rows, limit=15):
    if not rows:
        return "The access log is empty."
    lines = [f"{'Time':<21}{'Staff':<7}{'Patient':<11}Action", "-" * 52]
    for r in rows[-limit:]:
        lines.append(f"{r['timestamp']:<21}{r['staff_id']:<7}{r['patient_id']:<11}{r['action']}")
    return "\n".join(lines)
