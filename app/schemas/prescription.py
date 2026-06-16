from pydantic import BaseModel, Field
from typing import List, Optional


class Medication(BaseModel):
    medication_name: str = ""
    dosage: str = ""
    unit: str = ""
    frequency: str = ""
    route: str = ""
    duration: str = ""
    special_instructions: str = ""
    uncertainty_notes: str = ""


class Prescription(BaseModel):
    patient_name: str = ""
    prescriber_name: str = ""
    prescription_date: str = ""
    medications: List[Medication] = []


class PrescriptionRecordResponse(BaseModel):
    id: int
    source_file: str
    ocr_text: str
    extracted_json: str
    review_status: str
    reviewer_notes: str = ""
    
    class Config:
        from_attributes = True