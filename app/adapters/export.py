import json
import csv
from pathlib import Path

from app.database.db import SessionLocal
from app.database.models import PrescriptionRecord


def export_json():

    db = SessionLocal()

    records = db.query(
        PrescriptionRecord
    ).filter(
        PrescriptionRecord.status.in_(
            ["approved", "edited"]
        )
    ).all()

    db.close()

    data = []

    for record in records:

        data.append({
            "id": record.id,
            "source_file": record.source_file,
            "status": record.status,
            "reviewer_notes": record.reviewer_notes,
            "extracted_data": json.loads(
                record.extracted_json
            )
        })

    export_path = (
        Path("exports")
        / "prescriptions.json"
    )

    export_path.parent.mkdir(
        exist_ok=True
    )

    with open(
        export_path,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            data,
            f,
            indent=4
        )

    return str(export_path)





def export_csv():

    db = SessionLocal()

    records = db.query(
        PrescriptionRecord
    ).filter(
        PrescriptionRecord.status.in_(
            ["approved", "edited"]
        )
    ).all()

    db.close()

    export_path = (
        Path("exports")
        / "prescriptions.csv"
    )

    export_path.parent.mkdir(
        exist_ok=True
    )

    with open(
        export_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        writer.writerow([
            "id",
            "source_file",
            "status",
            "reviewer_notes"
        ])

        for record in records:

            writer.writerow([
                record.id,
                record.source_file,
                record.status,
                record.reviewer_notes
            ])

    return str(export_path)