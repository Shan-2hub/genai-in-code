import json
from collections import Counter
from pathlib import Path
from pydantic import ValidationError
from schema_gen import ReleaseNote, client, MODEL

MAX_ATTEMPTS = 3

def generate_valid(context: str, demonstrate_repair: bool = False):
    messages = [
        {"role": "system", "content": "Return only JSON matching the ReleaseNote schema. Do not invent citations."},
        {"role": "user", "content": context},
    ]
    events = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        if demonstrate_repair and attempt == 1:
            messages.append({"role": "user", "content": "CONTROLLED REPAIR DEMONSTRATION: intentionally return invalid JSON data with title='x' and omit the audience field. Do not repair it yet; the next message will contain the validation error."})
        raw = client.chat.completions.create(
            model=MODEL, temperature=0.2,
            response_format={"type": "json_object"}, messages=messages,
        ).choices[0].message.content or ""
        try:
            note = ReleaseNote.model_validate_json(raw)
            events.append({"attempt": attempt, "accepted": True, "raw": raw})
            return note, attempt, events
        except ValidationError as err:
            error_text = "; ".join(f"{e['loc']}: {e['msg']}" for e in err.errors())
            events.append({"attempt": attempt, "accepted": False, "raw": raw, "validation_error": error_text, "feedback_sent_verbatim": error_text})
            messages.extend([
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "Validation failed -> " + error_text + ". This is the exact validator feedback. Fix only the failing fields, preserve valid content, and return the complete JSON object."},
            ])
    raise RuntimeError(f"No valid output after {MAX_ATTEMPTS} attempts")

if __name__ == "__main__":
    Path("outputs").mkdir(exist_ok=True)
    Path("traces").mkdir(exist_ok=True)
    notes, trace, distribution = [], [], Counter()
    for i in range(30):
        note, attempts, events = generate_valid(
            f"Write a product release note for inventory/workspace feature {i+1}. Use realistic internally consistent details and cite DOC-01.",
            demonstrate_repair=(i == 0),
        )
        notes.append(note.model_dump())
        distribution[attempts] += 1
        trace.append({"sample": i+1, "attempts": attempts, "events": events, "accepted": note.model_dump()})
        print(f"Repair sample {i+1}/30: valid after {attempts} attempt(s)")
    Path("outputs/repair_notes.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
    Path("outputs/repair_attempt_distribution.json").write_text(json.dumps(dict(distribution), indent=2), encoding="utf-8")
    Path("traces/repair_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print("Attempt distribution:", dict(distribution))
