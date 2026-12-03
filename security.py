"""security.py - staff login (PIN check) and role-based permissions.

The QR code only contains a patient ID. Real records are shown only after a
staff member logs in, and what they can see depends on their role.

NOTE: PINs are stored as SHA-256 hashes (never as plain text). A real system
would also add a random 'salt' and lock the account after failed attempts.
"""

import hashlib

# What each role is allowed to do (a dictionary of sets)
ROLE_PERMISSIONS = {
    "receptionist": {"register", "search", "scan_basic"},
    "doctor": {"search", "scan_basic", "scan_full", "add_visit", "add_lab", "report"},
    "admin": {"register", "search", "scan_basic", "scan_full", "add_visit",
              "add_lab", "report", "log", "sample"},
}


def hash_pin(pin):
    """Return the SHA-256 hash of a PIN as text."""
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def check_login(staff_list, staff_id, pin):
    """Return the staff dictionary if ID and PIN are correct, else None."""
    for staff in staff_list:
        if staff["staff_id"].upper() == staff_id.strip().upper():
            if staff["pin_hash"] == hash_pin(pin.strip()):
                return staff
    return None


def can(role, action):
    """True if the role is allowed to do the action."""
    return action in ROLE_PERMISSIONS.get(role, set())
