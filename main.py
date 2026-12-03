"""main.py - MediQR: QR-based unified patient record system (SIMULATION).

Run with:   python main.py

All patient data is FAKE. This file only talks to the user (login, menus,
input checking). The real work is done in the other modules:
    storage.py   - CSV files           security.py - login and roles
    alerts.py    - safety rules        qr_tools.py - QR text / image
    reports.py   - text views
"""

import os
from datetime import date, datetime

import storage
import security
import alerts
import qr_tools
import reports

HOSPITAL_NAME = "City General Hospital"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


# ------------------------------------------------------------ safe input helpers
def ask_text(prompt):
    """Ask until the user types something non-empty."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  Input cannot be empty. Try again.")


def ask_float(prompt, low, high):
    """Ask for a number between low and high (inclusive)."""
    while True:
        try:
            value = float(input(prompt))
            if low <= value <= high:
                return value
            print(f"  Please enter a number from {low:g} to {high:g}.")
        except ValueError:
            print("  That is not a number. Try again.")


def ask_int(prompt, low, high):
    while True:
        try:
            value = int(input(prompt))
            if low <= value <= high:
                return value
            print(f"  Please enter a number from {low} to {high}.")
        except ValueError:
            print("  That is not a whole number. Try again.")


def ask_date(prompt):
    """Ask for a past date in YYYY-MM-DD format."""
    while True:
        try:
            value = datetime.strptime(input(prompt).strip(), storage.DATE_FORMAT).date()
        except ValueError:
            print("  Use the format YYYY-MM-DD, e.g. 1999-05-12.")
            continue
        if value > date.today():
            print("  The date cannot be in the future.")
            continue
        return value


def ask_choice(prompt, options):
    """Ask until the answer matches one of the options (case-insensitive)."""
    lookup = {o.lower(): o for o in options}
    while True:
        answer = input(prompt).strip().lower()
        if answer in lookup:
            return lookup[answer]
        print("  Please choose one of: " + ", ".join(options))


def ask_phone(prompt):
    """Ask for a 10-digit phone number."""
    while True:
        text = input(prompt).strip()
        if text.isdigit() and len(text) == 10:
            return text
        print("  Enter exactly 10 digits.")


def ask_yes_no(prompt):
    while True:
        answer = input(prompt + " (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("  Please type y or n.")


def ask_patient(prompt="Scan QR (or type patient ID): "):
    """Read a QR text / ID and return the patient, or None if not found."""
    patient_id = qr_tools.parse_payload(ask_text(prompt))
    patient = storage.find_patient(storage.load_patients(), patient_id)
    if patient is None:
        print(f"  No patient found with ID '{patient_id}'.")
    return patient


# ------------------------------------------------------------ menu actions
# Every action receives 'staff' (the logged-in person) and does one job.
def register_action(staff):
    print("\n--- Register a new patient ---")
    name = ask_text("Full name: ")
    dob = ask_date("Date of birth (YYYY-MM-DD): ")
    gender = ask_choice("Gender (Male/Female/Other): ", ["Male", "Female", "Other"])
    blood = ask_choice("Blood group (e.g. B+): ", BLOOD_GROUPS).upper()
    phone = ask_phone("Phone (10 digits): ")
    raw = input("Known allergies, separated by commas (press Enter if none): ")
    allergies = [a.strip().title() for a in raw.split(",") if a.strip()]
    patient = storage.add_patient(name, dob, gender, blood, phone, allergies)
    storage.log_access(staff["staff_id"], patient["patient_id"], "REGISTER")
    print(f"\nRegistered {name}. Patient ID: {patient['patient_id']}")
    print(f"QR text: {qr_tools.make_payload(patient['patient_id'])}")
    path = qr_tools.save_qr(patient["patient_id"], os.path.join(OUTPUT_DIR, "qr"))
    print(f"QR image saved to {path}" if path else
          "(QR image skipped: install it with  pip install qrcode[pil]  )")


def scan_action(staff):
    print("\n--- Scan patient QR ---")
    patient = ask_patient()
    if patient is None:
        return
    today = date.today()
    if security.can(staff["role"], "scan_full"):
        pid = patient["patient_id"]
        storage.log_access(staff["staff_id"], pid, "VIEW_FULL")
        print()
        print(reports.full_record_text(patient, storage.load_visits(pid),
                                       storage.load_labs(pid), today))
    else:
        storage.log_access(staff["staff_id"], patient["patient_id"], "VIEW_BASIC")
        print()
        print(reports.basic_view_text(patient, today))


def search_action(staff):
    print("\n--- Search patient by name ---")
    found = storage.search_patients(storage.load_patients(), ask_text("Name contains: "))
    print(reports.patient_list_text(found, date.today()))


def add_visit_action(staff):
    print("\n--- Add visit / prescription ---")
    patient = ask_patient()
    if patient is None:
        return
    diagnosis = ask_text("Diagnosis: ").title()
    raw = input("Medicines prescribed, separated by commas (Enter if none): ")
    medicines = [m.strip()[:1].upper() + m.strip()[1:] for m in raw.split(",") if m.strip()]
    notes = input("Notes (optional): ").strip()

    warnings = alerts.check_drug_allergies(patient["allergies"], medicines)
    if warnings:
        print("\n!! SAFETY WARNING !!")
        for w in warnings:
            print("  *", w)
        if not ask_yes_no("Save this prescription anyway?"):
            print("Visit NOT saved.")
            return
    storage.add_visit(patient["patient_id"], date.today(), HOSPITAL_NAME,
                      staff["name"], diagnosis, medicines, notes)
    storage.log_access(staff["staff_id"], patient["patient_id"], "ADD_VISIT")
    print("Visit saved.")


def add_lab_action(staff):
    print("\n--- Add lab result ---")
    patient = ask_patient()
    if patient is None:
        return
    print("Tests with normal ranges: " + ", ".join(alerts.LAB_NAMES))
    test = alerts.clean_test_name(ask_text("Test name: "))
    value = ask_float("Result value: ", 0, 100000)
    default_unit = alerts.LAB_RANGES.get(test.lower(), (0, 0, ""))[2]
    unit = input(f"Unit [{default_unit}]: ").strip() or default_unit or "-"
    storage.add_lab(patient["patient_id"], date.today(), test, value, unit)
    storage.log_access(staff["staff_id"], patient["patient_id"], "ADD_LAB")
    flag = alerts.flag_lab(test, value)
    print(f"Saved. Result is {flag}." if flag != "UNKNOWN"
          else "Saved. (No normal range stored for this test.)")


def report_action(staff):
    print("\n--- Save patient summary ---")
    patient = ask_patient()
    if patient is None:
        return
    pid = patient["patient_id"]
    text = reports.full_record_text(patient, storage.load_visits(pid),
                                    storage.load_labs(pid), date.today())
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, f"{pid}_summary.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    storage.log_access(staff["staff_id"], pid, "EXPORT_SUMMARY")
    print(f"Summary saved to {path}")


def log_action(staff):
    print("\n--- Access log (latest entries) ---")
    print(reports.access_log_text(storage.load_access_log()))


def sample_action(staff):
    print("\n--- Reload FAKE sample data ---")
    if ask_yes_no("This replaces ALL patients, visits, labs and staff. Continue?"):
        storage.create_sample_data(date.today())
        print("Sample data loaded. Please log in again.")


# (menu text, function, permission needed)
MENU_ITEMS = [
    ("Register new patient (+ QR)", register_action, "register"),
    ("Scan patient QR / view record", scan_action, "scan_basic"),
    ("Search patient by name", search_action, "search"),
    ("Add visit / prescription", add_visit_action, "add_visit"),
    ("Add lab result", add_lab_action, "add_lab"),
    ("Save patient summary (TXT)", report_action, "report"),
    ("View access log", log_action, "log"),
    ("Reload sample data", sample_action, "sample"),
]


# ------------------------------------------------------------ login and main loop
def login():
    """Give the user 3 tries. Returns the staff dictionary or None."""
    staff_list = storage.load_staff()
    for attempt in range(3):
        staff_id = input("Staff ID: ")
        pin = input("PIN: ")
        staff = security.check_login(staff_list, staff_id, pin)
        if staff:
            return staff
        print(f"  Wrong ID or PIN. ({2 - attempt} tries left)")
    return None


def menu_loop(staff):
    allowed = [item for item in MENU_ITEMS if security.can(staff["role"], item[2])]
    while True:
        print(f"\n===== MediQR - {staff['name']} ({staff['role']}) =====")
        for number, (label, _, _) in enumerate(allowed, start=1):
            print(f" {number}. {label}")
        print(" 0. Logout")
        choice = ask_int("Choose: ", 0, len(allowed))
        if choice == 0:
            return
        allowed[choice - 1][1](staff)


def main():
    print("MediQR - QR-based Patient Record System (demo with FAKE data)")
    if not storage.load_staff():
        storage.create_sample_data(date.today())
        print("First run: sample data created.")
        print("Demo logins ->  S001/1234 (doctor)  S002/4321 (receptionist)  S003/0000 (admin)")
    staff = login()
    if staff is None:
        print("Too many failed attempts. Goodbye.")
        return
    menu_loop(staff)
    print("Logged out.")


if __name__ == "__main__":
    main()
