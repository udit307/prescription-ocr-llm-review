from app.utils.confidence import calculate_confidence

def should_use_vision(
    confidence_score: float,
    threshold: float = 0.80
):
    """
    Determine if vision LLM should be used based on OCR confidence.
    Routes to Vision LLM if confidence is below the threshold (<80%).
    """
    if confidence_score < threshold:
        print(f"[Confidence Router] Low confidence score ({confidence_score:.2f}) - Routing to Vision LLM")
        return True
    else:        
        print(f"[Confidence Router] High confidence score ({confidence_score:.2f}) - Routing to Local Text LLM")
        return False