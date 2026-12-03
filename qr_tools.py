"""qr_tools.py - QR payloads and (optional) QR image creation.

The QR code stores ONLY the text  MEDIQR:<patient id>  - never any medical data.
Scanning a QR therefore just gives the hospital an ID to look up, and the
look-up still needs a staff login.

Creating the picture needs the 'qrcode' package (pip install qrcode[pil]).
If it is not installed the program still works: the staff member simply types
the ID, which is what a scanner would have given us anyway.
"""

import os

PREFIX = "MEDIQR:"


def make_payload(patient_id):
    """Text stored inside the QR code."""
    return PREFIX + patient_id


def parse_payload(text):
    """Turn scanned text (or a typed ID) into a clean patient ID.

    'MEDIQR:mq-000001' -> 'MQ-000001'    ' MQ-000001 ' -> 'MQ-000001'
    """
    text = text.strip()
    if text.upper().startswith(PREFIX):
        text = text[len(PREFIX):]
    return text.strip().upper()


def save_qr(patient_id, folder):
    """Save a QR image. Returns the file path, or None if 'qrcode' is missing."""
    try:
        import qrcode
    except ImportError:
        return None
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{patient_id}.png")
    qrcode.make(make_payload(patient_id)).save(path)
    return path
