import easyocr

reader = easyocr.Reader(['en'])


def extract_text(image):

    results = reader.readtext(image)

    extracted_blocks = []

    for bbox, text, confidence in results:

        extracted_blocks.append({
            "text": text,
            "confidence": float(confidence),
            "bbox": bbox
        })

    return extracted_blocks

# def extract_text(image):
#     result = reader.readtext(image)

#     extracted_text = "\n".join(
#         [r[1] for r in result]
#     )

#     return extracted_text