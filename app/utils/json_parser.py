import json
import re

def parse_json_response(
    text: str
):

    match = re.search(
        r"\{.*\}",
        text,
        re.DOTALL
    )

    if not match:
        raise ValueError(
            "No JSON found"
        )

    return json.loads(
        match.group()
    )