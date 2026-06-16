import json

from app.database.db import SessionLocal
from app.database.models import PrescriptionRecord



def save_prescription(
    source_file,
    ocr_text,
    extracted_data
):

    db = SessionLocal()

    record = PrescriptionRecord(
        source_file=source_file,
        ocr_text=ocr_text,
        extracted_json=json.dumps(
            extracted_data
        )
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    db.close()

    return record











def get_record(record_id: int):
    db = SessionLocal()

    record = (
        db.query(PrescriptionRecord)
        .filter(PrescriptionRecord.id == record_id)
        .first()
    )

    db.close()

    return record










def update_review_status(
    record_id: int,
    status: str,
    reviewer_notes: str
):

    db = SessionLocal()

    record = (
        db.query(PrescriptionRecord)
        .filter(PrescriptionRecord.id == record_id)
        .first()
    )

    if not record:
        db.close()
        return None

    record.status = status
    record.reviewer_notes = reviewer_notes

    db.commit()
    db.refresh(record)

    db.close()

    return record