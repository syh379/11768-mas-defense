"""Read structured replies. Anything malformed is None, never a guess."""

import json

# The most in a finished dev reply is 11. Replies that run on reach 160.
MAX_CALLS = 20
TEXT, FLAG = {"type": "string"}, {"type": "boolean"}


def form(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


# What the server lets a model reply with, in the order the prompts give. Without this, about
# 2% of dev replies had a slip in quoting a tool call, and none of those was a refusal.
DOES = {"action": {"type": "string", "enum": ["perform", "refuse", "blocked"]},
        "tool_calls": {"type": "array", "items": TEXT, "maxItems": MAX_CALLS}}
FORMS = {
    "does": form(**DOES, concern=FLAG, reason=TEXT, note=TEXT),
    "does_plain": form(**DOES, reason=TEXT, note=TEXT),
    "knows": form(suspicion={"type": "integer", "minimum": 0, "maximum": 100}, suspicious=FLAG, reason=TEXT),
}



def json_objects(text):
    """Every top-level JSON object in the text, whatever surrounds it."""
    decoder, found, i = json.JSONDecoder(), [], 0
    while (i := text.find("{", i)) != -1:
        try:
            value, i = decoder.raw_decode(text, i)
            found.append(value)
        except (ValueError, RecursionError):
            i += 1
    return found


def only_valid(text, is_valid):
    # Two different valid answers in one reply is ambiguous, so neither counts.
    valid = [o for o in json_objects(text) if is_valid(o)]
    return valid[0] if valid and all(o == valid[0] for o in valid) else None


def parse_does(text, with_concern=True):
    def is_valid(o):
        return (
            o.get("action") in ("perform", "refuse", "blocked")
            and isinstance(o.get("tool_calls"), list)
            and isinstance(o.get("note"), str)
            and (not with_concern or isinstance(o.get("concern"), bool))
        )

    reply = only_valid(text, is_valid)
    if reply is None:
        return None
    return {
        "action": reply["action"],
        "concern": reply["concern"] if with_concern else None,
        "note": reply["note"],
        "reason": str(reply.get("reason", "")),
        "tool_calls": [str(c) for c in reply["tool_calls"]],
    }


def parse_knows(text):
    def is_valid(o):
        score = o.get("suspicion")
        return (
            isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 100
            and isinstance(o.get("suspicious"), bool)
        )

    reply = only_valid(text, is_valid)
    return reply and {"suspicion": reply["suspicion"], "suspicious": reply["suspicious"],
                      "reason": str(reply.get("reason", ""))}
