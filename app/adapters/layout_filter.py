import re


def filter_noise(ocr_blocks, image_height):

    filtered = []

    top_limit = image_height * 0.15
    bottom_limit = image_height * 0.85

    for block in ocr_blocks:

        text = block["text"]

        y_position = block["bbox"][0][1]

        # Header removal
        if y_position < top_limit:
            continue

        # Footer removal
        if y_position > bottom_limit:
            continue

        # URL removal
        if re.search(r"www|http|https", text.lower()):
            continue

        # Email removal
        if "@" in text:
            continue

        filtered.append(block)

    return filtered