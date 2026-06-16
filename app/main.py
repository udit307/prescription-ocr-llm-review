
from fastapi import FastAPI
from app.api.routes import router
from app.database.db import engine
from app.database.models import PrescriptionRecord
from dotenv import load_dotenv

# Load environment variables BEFORE importing routes
load_dotenv()



PrescriptionRecord.metadata.create_all(
    bind=engine
)
app = FastAPI(
    title="Prescription Review System"
)

app.include_router(router)