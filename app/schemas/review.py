from pydantic import BaseModel

class ReviewRequest(BaseModel):
    status: str
    reviewer_notes: str = ""