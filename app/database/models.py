from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text

from app.database.db import Base



class PrescriptionRecord(Base):

    __tablename__ = "prescriptions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    source_file = Column(String)

    ocr_text = Column(Text)

    extracted_json = Column(Text)

    status = Column(
        String,
        default="pending"
    )

    reviewer_notes = Column(
        Text,
        default=""
    )