import os
import io
import base64
import time
from groq import Groq
from app.utils.json_parser import parse_json_response
from pathlib import Path
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

def compress_image_for_api(image_path: str, max_size: int = 1024) -> str:
    """
    Resizes the image and converts it to a Base64 string,
    which is the required format for Groq's Vision API.
    """
    with Image.open(image_path) as img:
        # Convert to RGB if it's a PNG with transparency
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
            
        # Resize if the image is too large
        if max(img.size) > max_size:
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
        # Save to an in-memory bytes buffer
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='JPEG', quality=85)
        
        # Encode bytes to base64 string
        base64_encoded = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
        return base64_encoded

def extract_with_vision(image_path: str) -> dict:
    """Extract structured JSON from prescription image using Groq's Llama 3.2 Vision."""

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY environment variable not set. "
            "Get your API key from: https://console.groq.com/keys"
        )
    
    # Initialize Groq Client
    client = Groq(api_key=api_key)
    
    if not Path(image_path).exists():
        raise RuntimeError(f"Image file not found: {image_path}")
    
    # Get the compressed Base64 string of the image
    base64_image = compress_image_for_api(image_path)
    
    # STRICT PROMPT: Added your Facts vs Inferences rules
    prompt = """You are an expert at reading medical prescriptions from images.
Extract the prescription details into a structured JSON object.

CRITICAL RULES:

1. LITERAL TRANSCRIPTION (NO AUTOCORRECT): Transcribe Patient Name,
   Prescriber Name, and Date EXACTLY character-by-character as written.
   Do not auto-correct, "fix" spelling, or guess names (e.g. do not
   write 'Reena Deen' if the text says 'Rinku devi'). If a field is
   messy or ambiguous, leave it blank "" and place your best guess
   in "uncertainty_notes".

2. FACTS VS INFERENCES: Put only what is clearly visible in the main
   fields. If any part of a value is ambiguous (e.g. a date digit that
   looks like an 8 or a 5), leave that field blank "" and explain your
   guess in "uncertainty_notes".

3. FREQUENCY INTERPRETATION (M-A-N FORMAT):
   Indian prescriptions use a Morning–Afternoon–Night (M-A-N) numeric
   notation. Always capture the raw code in "frequency_code" and the
   human-readable label in "frequency" using the table below.

   | frequency_code | frequency                                    |
   |----------------|----------------------------------------------|
   | 1-0-0          | Once daily (morning)                         |
   | 0-1-0          | Once daily (afternoon/noon)                  |
   | 0-0-1          | Once daily (night)                           |
   | 1-1-0          | Twice daily (morning and afternoon)          |
   | 1-0-1          | Twice daily (morning and night)              |
   | 0-1-1          | Twice daily (afternoon and night)            |
   | 1-1-1          | Thrice daily (morning, afternoon, and night) |
   | 1-1-1-1        | Four times daily (every 6 hours)             |

   If the code is written as an abbreviation instead, map it as follows:
   OD → "Once daily" | BD/BID → "Twice daily" | TDS/TID → "Thrice daily"
   QID → "Four times daily" | SOS/PRN → "As needed"

   If the code does not match any pattern above, copy it as-is into
   "frequency_code", leave "frequency" blank "", and explain in
   "uncertainty_notes".

4. DOSE COMPUTATION: If two strengths are shown (e.g. "200 mg / 5 ml;
   give 10 ml"), compute and record the actual administered dose and
   unit. Show your working in "uncertainty_notes".

5. ADVICE vs MEDICATION: Items prefixed with "Adv:" or "Advice:" are
   advisory/topical items, not oral tablets. Still capture them in the
   medications array but set "route" to "Topical" (or the correct route)
   and note it in "uncertainty_notes".

6. VALID JSON ONLY: Return strictly valid, parseable JSON — no markdown,
   no code fences, no extra text before or after the object. Every
   key-value pair must be properly comma-separated.

7. STANDARD ARRAYS: The medications array MUST use standard JSON array
   syntax: [ {}, {} ]. Never output indexed objects (e.g. `0: {}`).

Schema:
{
  "patient_name": "",
  "prescriber_name": "",
  "prescription_date": "",
  "medications": [
    {
      "medication_name": "",
      "dosage": "",
      "unit": "",
      "frequency_code": "",
      "frequency": "",
      "route": "",
      "duration": "",
      "special_instructions": "",
      "uncertainty_notes": ""
    }
  ]
}"""

    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Call Groq API with Llama 3.2 Vision
            completion = client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text", 
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.0, # 0.0 forces the model to be strict and factual
                max_completion_tokens=8192,
                top_p=1,
                stream=False,
                response_format={"type": "json_object"}
            )
            
            # Extract the response text
            extracted_text = completion.choices[0].message.content.strip()
            
            if not extracted_text:
                raise ValueError("Groq API returned empty text from image")
            
            print(f"[Vision LLM - Groq] Extracted JSON:\n{extracted_text}\n")
            
            # Parse it straight into a dictionary using your existing utility
            return parse_json_response(extracted_text)
        
        except Exception as e:
            error_msg = str(e)
            
            # Handle rate limits (429) or temporary server errors (503)
            if ("503" in error_msg or "429" in error_msg) and attempt < max_retries - 1:
                sleep_time = 2 ** attempt  # Waits 1s, then 2s
                print(f"[Vision LLM] Groq API busy. Retrying in {sleep_time}s... (Attempt {attempt + 1}/{max_retries})")
                time.sleep(sleep_time)
                continue
                
            # Hard errors (Auth failure, invalid requests)
            if "api_key" in error_msg.lower() or "authentication" in error_msg.lower():
                raise RuntimeError("Groq API authentication failed. Invalid or missing API key.")
            else:
                raise RuntimeError(f"Groq Vision API error: {error_msg}")











































































































# import os
# import io
# import base64
# import time
# from groq import Groq
# from app.utils.json_parser import parse_json_response
# from pathlib import Path
# from PIL import Image

# def compress_image_for_api(image_path: str, max_size: int = 1024) -> str:
#     """
#     Resizes the image and converts it to a Base64 string,
#     which is the required format for Groq's Vision API.
#     """
#     with Image.open(image_path) as img:
#         # Convert to RGB if it's a PNG with transparency
#         if img.mode in ("RGBA", "P"):
#             img = img.convert("RGB")
            
#         # Resize if the image is too large
#         if max(img.size) > max_size:
#             img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
#         # Save to an in-memory bytes buffer
#         img_byte_arr = io.BytesIO()
#         img.save(img_byte_arr, format='JPEG', quality=85)
        
#         # Encode bytes to base64 string
#         base64_encoded = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
#         return base64_encoded

# def extract_with_vision(image_path: str) -> dict:
#     """Extract structured JSON from prescription image using Groq's Llama 3.2 Vision."""

#     api_key = os.getenv("GROQ_API_KEY", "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")
#     if not api_key:
#         raise RuntimeError(
#             "GROQ_API_KEY environment variable not set. "
#             "Get your API key from: https://console.groq.com/keys"
#         )
    
#     # Initialize Groq Client
#     client = Groq(api_key=api_key)
    
#     if not Path(image_path).exists():
#         raise RuntimeError(f"Image file not found: {image_path}")
    
#     # Get the compressed Base64 string of the image
#     base64_image = compress_image_for_api(image_path)
    
#     prompt = """You are an expert at reading medical prescriptions from images.
# Extract the prescription details into a structured JSON object.
# Return ONLY a valid JSON object with NO explanations, NO markdown, NO code blocks.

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
# }"""

#     max_retries = 3
#     for attempt in range(max_retries):
#         try:
#             # Call Groq API with Llama 3.2 Vision
#             completion = client.chat.completions.create(
#                 model="meta-llama/llama-4-scout-17b-16e-instruct",
#                 messages=[
#                     {
#                         "role": "user",
#                         "content": [
#                             {
#                                 "type": "text", 
#                                 "text": prompt
#                             },
#                             {
#                                 "type": "image_url",
#                                 "image_url": {
#                                     "url": f"data:image/jpeg;base64,{base64_image}"
#                                 }
#                             }
#                         ]
#                     }
#                 ],
#                 temperature=0.1, # Low temperature to ensure strict JSON formatting
#                 max_completion_tokens=8192,
#                 top_p=1,
#                 stream=False # We need the complete JSON string before returning
#             )
            
#             # Extract the response text
#             extracted_text = completion.choices[0].message.content.strip()
            
#             if not extracted_text:
#                 raise ValueError("Groq API returned empty text from image")
            
#             print(f"[Vision LLM - Groq] Extracted JSON:\n{extracted_text}\n")
            
#             # Parse it straight into a dictionary using your existing utility
#             return parse_json_response(extracted_text)
        
#         except Exception as e:
#             error_msg = str(e)
            
#             # Handle rate limits (429) or temporary server errors (503)
#             if ("503" in error_msg or "429" in error_msg) and attempt < max_retries - 1:
#                 sleep_time = 2 ** attempt  # Waits 1s, then 2s
#                 print(f"[Vision LLM] Groq API busy. Retrying in {sleep_time}s... (Attempt {attempt + 1}/{max_retries})")
#                 time.sleep(sleep_time)
#                 continue
                
#             # Hard errors (Auth failure, invalid requests)
#             if "api_key" in error_msg.lower() or "authentication" in error_msg.lower():
#                 raise RuntimeError("Groq API authentication failed. Invalid or missing API key.")
#             else:
#                 raise RuntimeError(f"Groq Vision API error: {error_msg}")






















































































# import os
# import io
# from google import genai
# from google.genai import types
# from app.utils.json_parser import parse_json_response
# from pathlib import Path
# from PIL import Image
# from groq import Groq

# def compress_image_for_api(image_path: str, max_size: int = 1024) -> bytes:
#     """
#     Resizes the image to a maximum dimension while maintaining aspect ratio,
#     converting it to JPEG bytes to save API bandwidth and tokens.
#     """
#     with Image.open(image_path) as img:
#         # Convert to RGB if it's a PNG with transparency
#         if img.mode in ("RGBA", "P"):
#             img = img.convert("RGB")
            
#         # Resize if the image is too large
#         if max(img.size) > max_size:
#             img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
#         # Save to an in-memory bytes buffer
#         img_byte_arr = io.BytesIO()
#         img.save(img_byte_arr, format='JPEG', quality=85)
#         return img_byte_arr.getvalue()

# def extract_with_vision(image_path: str) -> dict:
#     """Extract structured JSON from prescription image using Google's Gemini API."""

#     api_key = os.getenv("GEMINI_API_KEY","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")
#     if not api_key:
#         raise RuntimeError(
#             "GEMINI_API_KEY environment variable not set. "
#             "Get your free API key from: https://aistudio.google.com/app/apikey"
#         )
    
#     client = genai.Client(api_key=api_key)
    
#     if not Path(image_path).exists():
#         raise RuntimeError(f"Image file not found: {image_path}")
    
#     # Compress the image to save massive amounts of API tokens
#     image_bytes = compress_image_for_api(image_path)
    
#     prompt = """You are an expert at reading medical prescriptions from images.
# Extract the prescription details into a structured JSON object.
# Return ONLY a valid JSON object with NO explanations, NO markdown, NO code blocks.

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
# }"""

#     try:
#         # We use gemini-1.5-flash as it has a much more generous free tier limit
#         response = client.models.generate_content(
#             model="openai/gpt-oss-120b",
#             contents=[
#                 types.Part.from_bytes(
#                     data=image_bytes,
#                     mime_type="image/jpeg" # We forced it to JPEG in the compression step
#                 ),
#                 prompt
#             ]
#         )
        
#         extracted_text = response.text.strip()
        
#         if not extracted_text:
#             raise ValueError("Gemini API returned empty text from image")
        
#         print(f"[Vision LLM - Gemini] Extracted JSON:\n{extracted_text}\n")
        
#         # Parse it straight into a dictionary
#         return parse_json_response(extracted_text)
    
#     except Exception as e:
#         error_msg = str(e)
#         if "API key" in error_msg or "Authentication" in error_msg:
#             raise RuntimeError("Gemini API authentication failed. Invalid or missing API key.")
#         elif "quota" in error_msg.lower() or "429" in error_msg:
#             raise RuntimeError("Gemini API quota exceeded. Please wait a minute before trying again.")
#         else:
#             raise RuntimeError(f"Gemini Vision API error: {error_msg}")