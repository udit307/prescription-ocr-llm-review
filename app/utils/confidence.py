def calculate_confidence(blocks):

    if not blocks:
        return 0.0

    total = sum(
        block["confidence"]
        for block in blocks
    )

    return total / len(blocks)