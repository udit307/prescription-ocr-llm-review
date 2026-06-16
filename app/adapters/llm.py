# app/adapters/llm.py

import ollama
import json
import re

from app.core.prompts import (
    PRESCRIPTION_EXTRACTION_PROMPT
)


def extract_json_from_response(content: str) -> dict:
    """Extract JSON from LLM response, handling markdown code blocks."""
    if not content or not content.strip():
        raise ValueError("Empty response from LLM")
    
    # Try to extract JSON from markdown code blocks
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', content)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        json_str = content.strip()
    
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse JSON: {e}")
        print(f"Content attempted: {json_str}")
        raise




def extract_prescription(
    ocr_text: str
):

    prompt = (
        PRESCRIPTION_EXTRACTION_PROMPT
        .format(text=ocr_text)
    )
    print("Prompt sent to LLM:")
    print(prompt)

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )
    content = response["message"]["content"]
    print("LLM Response:")
    print(content)
    
    return extract_json_from_response(content)



# def extract_prescription(ocr_text):

#     prompt = PRESCRIPTION_EXTRACTION_PROMPT.format(
#         text=ocr_text
#     )

#     response = ollama.chat(
#         model="llama3",
#         messages=[
#             {
#                 "role": "user",
#                 "content": prompt
#             }
#         ]
#     )

#     return response["message"]["content"]
    