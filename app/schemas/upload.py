from pydantic import BaseModel

class UploadResponse(BaseModel):
    message: str
    path: str