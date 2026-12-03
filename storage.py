"""storage.py - reading and writing CSV files (data layer).

Files (inside the 'data' folder):
    patients.csv    : patient_id, name, dob, gender, blood_group, phone, allergies
    visits.csv      : visit_id, patient_id, date, hospital, doctor, diagnosis, medicines, notes
    labs.csv        : lab_id, patient_id, date, test, value, unit
    staff.csv       : staff_id, name, role, pin_hash
    access_log.csv  : timestamp, staff_id, patient_id, action

Lists (allergies, medicines) are stored in one cell separated by ';'.
ALL DATA IN THIS PROJECT IS FAKE (made up for the demo).
"""

import csv
import os
from datetime import date, datetime, timedelta

from security import hash_pin

DATE_FORMAT = "%Y-%m-%d"
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

PATIENT_FIELDS = ["patient_id", "name", "dob", "gender", "blood_group", "phone", "allergies"]
VISIT_FIELDS = ["visit_id", "patient_id", "date", "hospital", "doctor", "diagnosis",
                "medicines", "notes"]
LAB_FIELDS = ["lab_id", "patient_id", "date", "test", "value", "unit"]
STAFF_FIELDS = ["staff_id", "name", "role", "pin_hash"]
LOG_FIELDS = ["timestamp", "staff_id", "patient_id", "action"]


# ---------------------------------------------------------------- low level
def _path(filename):
    return os.path.join(DATA_DIR, filename)


def _write_rows(filename, fields, rows):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(_path(filename), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        writer.writerows(rows)


def _append_row(filename, fields, row):
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(_path(filename)):
        _write_rows(filename, fields, [])
    with open(_path(filename), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(row)


def _read_rows(filename, fields):
    """Rows of a CSV file as dicts (the file is created if missing)."""
    if not os.path.exists(_path(filename)):
        _write_rows(filename, fields, [])
    with open(_path(filename), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _to_date(text):
    return datetime.strptime(text, DATE_FORMAT).date()


def split_list(text):
    """'Penicillin;Sulfa' -> ['Penicillin', 'Sulfa']   ('' -> [])"""
    return [item.strip() for item in text.split(";") if item.strip()]


def join_list(items):
    return ";".join(items)


def age_on(dob, today):
    """Age in whole years on the date 'today'."""
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


# ---------------------------------------------------------------- patients
def load_patients():
    patients = []
    for row in _read_rows("patients.csv", PATIENT_FIELDS):
        try:
            patients.append({"patient_id": row["patient_id"].strip().upper(),
                             "name": row["name"].strip(),
                             "dob": _to_date(row["dob"]),
                             "gender": row["gender"].strip(),
                             "blood_group": row["blood_group"].strip(),
                             "phone": row["phone"].strip(),
                             "allergies": split_list(row["allergies"])})
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # skip a damaged row instead of crashing
    return patients


def save_patients(patients):
    _write_rows("patients.csv", PATIENT_FIELDS,
                [[p["patient_id"], p["name"], p["dob"].strftime(DATE_FORMAT), p["gender"],
                  p["blood_group"], p["phone"], join_list(p["allergies"])] for p in patients])


def find_patient(patients, patient_id):
    for p in patients:
        if p["patient_id"] == patient_id.strip().upper():
            return p
    return None


def search_patients(patients, text):
    """Patients whose name contains the text (case-insensitive)."""
    text = text.strip().lower()
    return [p for p in patients if text in p["name"].lower()]


def add_patient(name, dob, gender, blood_group, phone, allergies):
    """Register a patient. Returns the new patient dictionary (with new ID)."""
    patients = load_patients()
    highest = 0
    for p in patients:
        try:
            highest = max(highest, int(p["patient_id"].split("-")[1]))
        except (IndexError, ValueError):
            pass
    patient = {"patient_id": f"MQ-{highest + 1:06d}", "name": name, "dob": dob,
               "gender": gender, "blood_group": blood_group, "phone": phone,
               "allergies": allergies}
    patients.append(patient)
    save_patients(patients)
    return patient


# ---------------------------------------------------------------- visits
def load_visits(patient_id=None):
    visits = []
    for row in _read_rows("visits.csv", VISIT_FIELDS):
        try:
            visit = {"visit_id": int(row["visit_id"]),
                     "patient_id": row["patient_id"].strip().upper(),
                     "date": _to_date(row["date"]),
                     "hospital": row["hospital"].strip(),
                     "doctor": row["doctor"].strip(),
                     "diagnosis": row["diagnosis"].strip(),
                     "medicines": split_list(row["medicines"]),
                     "notes": row["notes"].strip()}
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if patient_id is None or visit["patient_id"] == patient_id:
            visits.append(visit)
    return visits


def add_visit(patient_id, day, hospital, doctor, diagnosis, medicines, notes):
    visit_id = max([v["visit_id"] for v in load_visits()], default=0) + 1
    _append_row("visits.csv", VISIT_FIELDS,
                [visit_id, patient_id, day.strftime(DATE_FORMAT), hospital, doctor,
                 diagnosis, join_list(medicines), notes])
    return visit_id


# ---------------------------------------------------------------- labs
def load_labs(patient_id=None):
    labs = []
    for row in _read_rows("labs.csv", LAB_FIELDS):
        try:
            lab = {"lab_id": int(row["lab_id"]),
                   "patient_id": row["patient_id"].strip().upper(),
                   "date": _to_date(row["date"]),
                   "test": row["test"].strip(),
                   "value": float(row["value"]),
                   "unit": row["unit"].strip()}
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if patient_id is None or lab["patient_id"] == patient_id:
            labs.append(lab)
    return labs


def add_lab(patient_id, day, test, value, unit):
    lab_id = max([l["lab_id"] for l in load_labs()], default=0) + 1
    _append_row("labs.csv", LAB_FIELDS,
                [lab_id, patient_id, day.strftime(DATE_FORMAT), test, value, unit])
    return lab_id


# ---------------------------------------------------------------- staff
def load_staff():
    staff = []
    for row in _read_rows("staff.csv", STAFF_FIELDS):
        try:
            staff.append({"staff_id": row["staff_id"].strip().upper(),
                          "name": row["name"].strip(),
                          "role": row["role"].strip().lower(),
                          "pin_hash": row["pin_hash"].strip()})
        except (KeyError, AttributeError):
            continue
    return staff


# ---------------------------------------------------------------- access log
def log_access(staff_id, patient_id, action):
    """Record who looked at which patient and when (an audit trail)."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _append_row("access_log.csv", LOG_FIELDS, [stamp, staff_id, patient_id, action])


def load_access_log():
    return _read_rows("access_log.csv", LOG_FIELDS)


# ---------------------------------------------------------------- sample data
def create_sample_data(today=None):
    """Replace all data with a FAKE demo hospital. Dates are relative to 'today'."""
    if today is None:
        today = date.today()

    def ago(days):
        return (today - timedelta(days=days)).strftime(DATE_FORMAT)

    staff = [["S001", "Dr. Rao", "doctor", hash_pin("1234")],
             ["S002", "Neha (Reception)", "receptionist", hash_pin("4321")],
             ["S003", "Admin", "admin", hash_pin("0000")]]
    patients = [
        ["MQ-000001", "Ananya Mehta", "1999-05-12", "Female", "B+", "9000000001", "Penicillin"],
        ["MQ-000002", "Rahul Verma", "1985-11-02", "Male", "O+", "9000000002", "Sulfa;Aspirin"],
        ["MQ-000003", "Sunita Devi", "1962-07-21", "Female", "A-", "9000000003", ""],
        ["MQ-000004", "Arjun Nair", "1992-09-09", "Male", "AB+", "9000000004", "Ibuprofen"],
        ["MQ-000005", "Farah Khan", "1978-01-30", "Female", "O-", "9000000005", "Penicillin"],
    ]
    H1, H2 = "City General Hospital", "Sunrise Clinic"
    visits = [  # visit_id, patient, date, hospital, doctor, diagnosis, medicines, notes
        [1, "MQ-000001", ago(200), H1, "Dr. Rao", "Viral Fever", "Paracetamol", "Rest advised"],
        [2, "MQ-000001", ago(100), H2, "Dr. Iyer", "Migraine", "Sumatriptan", ""],
        [3, "MQ-000001", ago(45), H1, "Dr. Rao", "Migraine", "Sumatriptan", "Triggered by stress"],
        [4, "MQ-000001", ago(10), H1, "Dr. Rao", "Migraine", "Sumatriptan;Naproxen", "Third episode"],
        [5, "MQ-000002", ago(90), H1, "Dr. Rao", "Type 2 Diabetes", "Metformin", "Diet plan given"],
        [6, "MQ-000002", ago(20), H2, "Dr. Iyer", "Type 2 Diabetes", "Metformin", "Review in 3 months"],
        [7, "MQ-000003", ago(60), H1, "Dr. Rao", "Hypertension", "Amlodipine", ""],
        [8, "MQ-000003", ago(15), H1, "Dr. Rao", "Hypertension", "Amlodipine", "BP still high"],
        [9, "MQ-000004", ago(30), H2, "Dr. Iyer", "Sprained Ankle", "Paracetamol", "Crepe bandage"],
        [10, "MQ-000005", ago(120), H1, "Dr. Rao", "Throat Infection", "Azithromycin", ""],
    ]
    labs = [  # lab_id, patient, date, test, value, unit
        [1, "MQ-000001", ago(50), "Hemoglobin", 11.2, "g/dL"],
        [2, "MQ-000001", ago(12), "Hemoglobin", 10.8, "g/dL"],
        [3, "MQ-000002", ago(20), "Fasting Glucose", 142, "mg/dL"],
        [4, "MQ-000002", ago(20), "Creatinine", 1.1, "mg/dL"],
        [5, "MQ-000003", ago(15), "Creatinine", 1.6, "mg/dL"],
        [6, "MQ-000003", ago(15), "Systolic BP", 150, "mmHg"],
        [7, "MQ-000004", ago(30), "Hemoglobin", 14.5, "g/dL"],
    ]
    _write_rows("staff.csv", STAFF_FIELDS, staff)
    _write_rows("patients.csv", PATIENT_FIELDS, patients)
    _write_rows("visits.csv", VISIT_FIELDS, visits)
    _write_rows("labs.csv", LAB_FIELDS, labs)
    _write_rows("access_log.csv", LOG_FIELDS, [])
