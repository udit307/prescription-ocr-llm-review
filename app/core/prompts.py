# app/core/prompts.py

PRESCRIPTION_EXTRACTION_PROMPT = """You are an expert prescription extraction assistant.

Extract the following information from the OCR text and return ONLY a valid JSON object with NO explanations, NO markdown, NO code blocks. Return ONLY the JSON.

{{
  "patient_name": "",
  "prescriber_name": "",
  "prescription_date": "",
  "medications": [
    {{
      "medication_name": "",
      "dosage": "",
      "unit": "",
      "frequency": "",
      "route": "",
      "duration": "",
      "special_instructions": "",
      "uncertainty_notes": ""
    }}
  ]
}}

OCR TEXT:
{text}"""

# PRESCRIPTION_EXTRACTION_PROMPT = """
# You are an expert prescription data extraction assistant.

# Extract information from OCR text.

# Return ONLY valid JSON.

# Schema:

# {
#   "patient_name": "",
#   "prescriber_name": "",
#   "prescription_date": "",
#   "medications": [
#     {
#       "medication_name": "",
#       "dosage": "",
#       "unit": "",
#       "frequency": "",
#       "route": "",
#       "duration": "",
#       "special_instructions": "",
#       "uncertainty_notes": ""
#     }
#   ]
# }

# OCR TEXT:

# {text}
# """