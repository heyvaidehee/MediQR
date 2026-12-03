import tempfile
from datetime import date, timedelta
import storage
import security
import alerts
import qr_tools
TODAY = date(2026, 10, 5)

def fresh():
    storage.DATA_DIR = tempfile.mkdtemp()
    storage.create_sample_data(TODAY)


def visit(days_ago, diagnosis):
    return {"date": TODAY - timedelta(days=days_ago), "diagnosis": diagnosis}
def test_login_correct_and_wrong():
    fresh()
    staff = storage.load_staff()
    assert security.check_login(staff, "s001", "1234")["name"] == "Dr. Rao"   
    assert security.check_login(staff, "S001", "9999") is None
    assert security.check_login(staff, "S404", "1234") is None

def test_pin_is_not_stored_in_plain_text():
    fresh()
    for s in storage.load_staff():
        assert s["pin_hash"] not in ("1234", "4321", "0000")
        assert len(s["pin_hash"]) == 64

def test_role_permissions():
    assert security.can("doctor", "scan_full")
    assert not security.can("receptionist", "scan_full")
    assert not security.can("doctor", "register")
    assert security.can("admin", "log")
    assert not security.can("stranger", "search")


def test_allergy_conflict_found():
    w = alerts.check_drug_allergies(["Penicillin"], ["Amoxicillin 500mg"])
    assert len(w) == 1 and "Amoxicillin" in w[0]


def test_allergy_check_ignores_case_and_detects_direct_name():
    assert alerts.check_drug_allergies(["sulfa"], ["COTRIMOXAZOLE"])
    assert alerts.check_drug_allergies(["Latex"], ["latex gloves"])     


def test_no_conflict_for_safe_medicine_or_no_allergy():
    assert alerts.check_drug_allergies(["Penicillin"], ["Paracetamol"]) == []
    assert alerts.check_drug_allergies([], ["Amoxicillin"]) == []
    assert alerts.check_drug_allergies(["Penicillin"], []) == []

def test_lab_flag_boundaries():
    assert alerts.flag_lab("Hemoglobin", 12.0) == "NORMAL"     
    assert alerts.flag_lab("Hemoglobin", 11.9) == "LOW"
    assert alerts.flag_lab("hemoglobin", 17.5) == "NORMAL"      
    assert alerts.flag_lab("Hemoglobin", 17.6) == "HIGH"
    assert alerts.flag_lab("Vitamin D", 5) == "UNKNOWN"

def test_clean_test_name():
    assert alerts.clean_test_name("systolic bp") == "Systolic BP"
    assert alerts.clean_test_name(" vitamin d ") == "Vitamin D"

def test_latest_lab_result_is_used():
    fresh()
    labs = storage.load_labs("MQ-000001")                        
    assert alerts.latest_labs(labs)["hemoglobin"]["value"] == 10.8

def test_pattern_found_at_threshold():
    visits = [visit(10, "Migraine"), visit(50, "migraine"), visit(100, "Migraine")]
    assert alerts.repeated_conditions(visits, TODAY) == [("Migraine", 3)]

def test_pattern_not_found_below_threshold_or_outside_window():
    assert alerts.repeated_conditions([visit(10, "Cold"), visit(20, "Cold")], TODAY) == []
    old = [visit(10, "Cold"), visit(20, "Cold"), visit(400, "Cold")]   
    assert alerts.repeated_conditions(old, TODAY) == []

def test_patient_alerts_for_sample_patient():
    fresh()
    found = alerts.patient_alerts(storage.load_visits("MQ-000001"),
                                  storage.load_labs("MQ-000001"), TODAY)
    assert any(a.startswith("LAB: Hemoglobin") and "LOW" in a for a in found)
    assert any(a.startswith("PATTERN: 'Migraine'") for a in found)

def test_healthy_patient_has_no_alerts():
    fresh()
    assert alerts.patient_alerts(storage.load_visits("MQ-000004"),
                                 storage.load_labs("MQ-000004"), TODAY) == []


def test_qr_payload_round_trip():
    assert qr_tools.make_payload("MQ-000001") == "MEDIQR:MQ-000001"
    assert qr_tools.parse_payload("MEDIQR:MQ-000001") == "MQ-000001"
    assert qr_tools.parse_payload("  mediqr:mq-000001 ") == "MQ-000001"
    assert qr_tools.parse_payload(" mq-000002 ") == "MQ-000002"


def test_register_patient_gets_next_id_and_keeps_allergies():
    fresh()
    p = storage.add_patient("Test User", date(2000, 1, 1), "Male", "O+", "9999999999",
                            ["Penicillin", "Sulfa"])
    assert p["patient_id"] == "MQ-000006"
    saved = storage.find_patient(storage.load_patients(), "mq-000006")
    assert saved["allergies"] == ["Penicillin", "Sulfa"]

def test_patient_without_allergies_loads_empty_list():
    fresh()
    assert storage.find_patient(storage.load_patients(), "MQ-000003")["allergies"] == []

def test_add_visit_and_lab_get_new_ids():
    fresh()
    vid = storage.add_visit("MQ-000003", TODAY, "City General Hospital", "Dr. Rao",
                            "Cold", ["Paracetamol"], "")
    assert vid == 11 and len(storage.load_visits("MQ-000003")) == 3
    assert storage.add_lab("MQ-000003", TODAY, "Hemoglobin", 13.0, "g/dL") == 8

def test_search_and_unknown_patient():
    fresh()
    patients = storage.load_patients()
    assert [p["name"] for p in storage.search_patients(patients, "KHAN")] == ["Farah Khan"]
    assert storage.search_patients(patients, "zzz") == []
    assert storage.find_patient(patients, "MQ-999999") is None

def test_age_calculation():
    assert storage.age_on(date(1999, 5, 12), date(2026, 5, 11)) == 26   
    assert storage.age_on(date(1999, 5, 12), date(2026, 5, 12)) == 27   
def test_damaged_row_is_skipped_and_access_log_works():
    fresh()
    with open(storage._path("patients.csv"), "a", encoding="utf-8") as f:
        f.write("MQ-000099,Broken,not-a-date,Male,O+,1,\n")
    assert len(storage.load_patients()) == 5
    storage.log_access("S001", "MQ-000001", "VIEW_FULL")
    log = storage.load_access_log()
    assert log[-1]["staff_id"] == "S001" and log[-1]["action"] == "VIEW_FULL"

if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, func in tests:
        try:
            func()
            print(f"PASS  {name}")
        except AssertionError:
            failed += 1
            print(f"FAIL  {name}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
