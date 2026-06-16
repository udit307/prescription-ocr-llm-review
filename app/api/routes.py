
from fastapi import APIRouter, UploadFile
from fastapi import UploadFile, File
from app.adapters.ingestion import save_file
from app.adapters.layout_filter import filter_noise
from app.schemas.upload import UploadResponse
from app.adapters.preprocessing import preprocess_image
from app.adapters.ocr import extract_text
from app.schemas.ocr_response import OCRResponse
from app.adapters.llm import (
    extract_prescription
)
from app.schemas.prescription import (
    Prescription,
    PrescriptionRecordResponse
)
from fastapi import HTTPException
from app.adapters.review_store import (
    save_prescription
)
from app.database.db import SessionLocal
from app.database.models import PrescriptionRecord
from typing import List


from app.schemas.review import ReviewRequest

from app.adapters.review_store import (
    update_review_status
)
from app.adapters.export import (
    export_json,
    export_csv
)
from app.utils.confidence import calculate_confidence
from app.adapters.confidence_router import (
    should_use_vision
)
from app.adapters.vision_llm import extract_with_vision

from app.adapters.confidence_router import should_use_vision


router = APIRouter()

@router.post(
    "/upload",
    response_model=UploadResponse
)
async def upload_prescription(
    file: UploadFile = File(...)
):

    path = save_file(file)

    return UploadResponse(
        message="File uploaded successfully",
        path=path
    )


# Temporary helper to build LLM input from OCR blocks
def build_llm_text(blocks):

    return "\n".join(
        block["text"]
        for block in blocks
    )

def replace_nulls(obj):
    """Recursively replaces None (null) values in dictionaries/lists with empty strings."""
    if isinstance(obj, dict):
        return {k: replace_nulls(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [replace_nulls(v) for v in obj]
    elif obj is None:
        return ""
    return obj






@router.post(
    "/process",
    response_model=Prescription
)
async def process_prescription(
    file: UploadFile = File(...)
):

    # 1. Save Image
    path = save_file(file)

    # 2. Image Preprocessing (OpenCV)
    processed_image, image_height = preprocess_image(path)

    # 3. EasyOCR Extraction
    ocr_blocks = extract_text(processed_image)

    # 4. Layout Filtering (Header/Footer Removal)
    filtered_blocks = filter_noise(
        ocr_blocks,
        image_height
    )

    # 5. Confidence Scoring
    avg_confidence = calculate_confidence(filtered_blocks)
    use_vision = should_use_vision(avg_confidence)
    
    print(f"OCR Confidence: {avg_confidence:.2f}")

    # Build the fallback/baseline text from OCR blocks
    ocr_text = build_llm_text(filtered_blocks)

    if not ocr_text.strip() and not use_vision:
        raise HTTPException(
            status_code=400,
            detail="No text detected in image"
        )

    print("\nOCR OUTPUT:\n")
    print(ocr_text)

    # 6. OCR Confidence Check FORK
    if use_vision:
        # BRANCH A: < 80% -> Vision LLM Review -> Structured JSON
        try:
            print("[Processing] Low confidence. Using Vision LLM for direct JSON extraction...")
            result = extract_with_vision(path)
            print("[Processing] Vision LLM extraction successful")
        except Exception as e:
            print(f"[Processing] Vision extraction failed: {e}")
            print("[Processing] Falling back to traditional OCR text + Local LLM...")
            try:
                result = extract_prescription(ocr_text)
            except Exception as fallback_e:
                raise HTTPException(
                    status_code=422,
                    detail=f"Failed to extract prescription data (both vision and fallback failed): {str(fallback_e)}"
                )
    else:
        # BRANCH B: > 80% -> LLM Extraction -> Structured JSON
        try:
            print("[Processing] High confidence. Using Local LLM for text extraction...")
            result = extract_prescription(ocr_text)
            print("[Processing] Local LLM extraction successful")
        except Exception as e:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to extract prescription data: {str(e)}"
            )

    print("\nLLM OUTPUT:\n")
    print(result)

    result = replace_nulls(result)

    # 7. Validate & Human Review Hand-off
    validated = Prescription(**result)
    
    # 8. SQLite Save (Keep raw ocr_text so the human reviewer can still see it in the UI!)
    save_prescription(
        source_file=path,
        ocr_text=ocr_text,
        extracted_data=result
    )

    return validated









@router.get("/records", response_model=List[PrescriptionRecordResponse])
async def get_records():

    db = SessionLocal()

    records = db.query(
        PrescriptionRecord
    ).all()

    db.close()

    # Convert status field to review_status for API response
    response_records = []
    for record in records:
        record_dict = {
            "id": record.id,
            "source_file": record.source_file,
            "ocr_text": record.ocr_text,
            "extracted_json": record.extracted_json,
            "review_status": record.status,
            "reviewer_notes": record.reviewer_notes
        }
        response_records.append(record_dict)
    
    return response_records


@router.put("/review/{record_id}")
async def review_record(
    record_id: int,
    review: ReviewRequest
):

    allowed_statuses = [
        "pending",
        "approved",
        "edited",
        "rejected"
    ]

    if review.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid review status"
        )

    record = update_review_status(
        record_id=record_id,
        status=review.status,
        reviewer_notes=review.reviewer_notes
    )

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Record not found"
        )

    return {
        "message": "Review updated successfully",
        "review_status": record.status,
        "id": record.id
    }
    




@router.get("/export/json")
async def export_json_file():

    file_path = export_json()

    return {
        "message": "JSON exported successfully",
        "file_path": file_path
    }


@router.get("/export/csv")
async def export_csv_file():

    file_path = export_csv()

    return {
        "message": "CSV exported successfully",
        "file_path": file_path
    }



# @router.get("/confidence-check")
# async def confidence_check(
#     file: UploadFile = File(...)
# ):

#     path = save_file(file)

#     processed_image, image_height = preprocess_image(path)

#     ocr_blocks = extract_text(processed_image)

#     filtered_blocks = filter_noise(
#         ocr_blocks,
#         image_height
#     )

#     avg_confidence = calculate_confidence(filtered_blocks)
#     use_vision = should_use_vision(avg_confidence)

#     return {
#         "average_confidence": avg_confidence,
#         "use_vision": use_vision
#     }




# @router.post(
#     "/ocr",
#     response_model=OCRResponse
# )
# async def run_ocr(path: str):

#     processed_image = preprocess_image(path)

#     text = extract_text(
#         processed_image
#     )

#     return {
#         "extracted_text": text
#     }





# @router.post("/extract")
# async def extract_data():

#     result = extract_prescription(
#     ocr_text
#     )

    

#     validated = Prescription(
#         **result
#     )

#     return validated

