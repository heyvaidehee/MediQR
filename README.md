# MediQR: QR-Based Unified Patient Record System

Course: Computational Thinking and Programming (2026CSAE100)
All patient data is FAKE (classroom simulation).

## Run
```
python main.py            # the program (fake sample data is created on first run)
python test_mediqr.py     # automated tests
```
Python 3.8+ only. Optional: `pip install qrcode[pil]` to create QR images (saved in output/qr/).
Without it the program still works: type the patient ID (or MEDIQR:<ID>) instead of scanning.

## Demo logins
| Staff ID | PIN  | Role         |
|----------|------|--------------|
| S001     | 1234 | doctor       |
| S002     | 4321 | receptionist |
| S003     | 0000 | admin        |

Try: log in as S001, scan MQ-000001 (alerts appear), then add a visit with Amoxicillin (allergy warning).
Log in as S002 and scan the same patient: only basic details are shown.

## Files
- main.py       login, role-based menu, input checking
- storage.py    CSV reading/writing, IDs, sample data
- security.py   PIN hashing, login check, role permissions
- alerts.py     allergy, lab-range and repeated-illness rules
- qr_tools.py   QR text and optional QR image
- reports.py    text views
- test_mediqr.py tests
- data/ output/ created automatically
