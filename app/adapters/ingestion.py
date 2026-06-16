from pathlib import Path
import shutil
from fastapi import UploadFile

UPLOAD_DIR = Path("uploads")

def save_file(file: UploadFile):

    extension = file.filename.split(".")[-1].lower()

    if extension in ["jpg", "jpeg", "png"]:
        save_path = UPLOAD_DIR / "images" / file.filename

    elif extension == "pdf":
        save_path = UPLOAD_DIR / "pdfs" / file.filename

    else:
        raise ValueError("Unsupported file type")

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return str(save_path)