import json
import os
from pathlib import Path
from typing import List
import numpy as np
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

load_dotenv()
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

class GroundedChange(BaseModel):
    text: str = Field(min_length=12)
    citation_ids: List[str] = Field(min_length=1)

class GroundedNote(BaseModel):
    title: str = Field(min_length=5, max_length=100)
    summary: str = Field(min_length=30, max_length=500)
    changes: List[GroundedChange] = Field(min_length=3, max_length=8)

def chunk_corpus(folder="corpus", size=600):
    chunks = {}
    for path in sorted(Path(folder).glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        for start in range(0, len(text), size):
            chunks[f"{path.stem}#{start // size}"] = text[start:start + size]
    if len(chunks) < 20:
        raise ValueError(f"Expected at least 20 corpus chunks; found {len(chunks)}")
    return chunks

CHUNKS = chunk_corpus()
IDS = list(CHUNKS)

def embed(texts):
    response = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return np.asarray([item.embedding for item in response.data], dtype=np.float32)

MATRIX = embed(list(CHUNKS.values()))
MATRIX_NORMS = np.linalg.norm(MATRIX, axis=1)

def retrieve(query, k=4):
    vector = embed([query])[0]
    scores = MATRIX @ vector / (MATRIX_NORMS * np.linalg.norm(vector) + 1e-12)
    indexes = scores.argsort()[-k:][::-1]
    return [(IDS[i], CHUNKS[IDS[i]], float(scores[i])) for i in indexes]

def verify_citations(citation_ids):
    return [item for item in citation_ids if item not in CHUNKS]

def generate_grounded_note(query, hits):
    evidence = "\n\n".join(f"CITATION ID: {cid}\nSOURCE TEXT: {txt}" for cid, txt, _score in hits)
    allowed = {cid for cid, _txt, _score in hits}
    messages = [
        {"role": "system", "content": "Return JSON only with title, summary, and at least 3 changes. Each change has text and citation_ids. Use only IDs in supplied evidence; do not add facts absent from evidence."},
        {"role": "user", "content": f"REQUEST:\n{query}\n\nRETRIEVED EVIDENCE:\n{evidence}"},
    ]
    last_error = "unknown"
    for _attempt in range(1, 4):
        raw = client.chat.completions.create(model=MODEL, temperature=0.1, response_format={"type": "json_object"}, messages=messages).choices[0].message.content or "{}"
        try:
            note = GroundedNote.model_validate_json(raw)
            for change in note.changes:
                invalid = verify_citations(change.citation_ids)
                if invalid:
                    raise ValueError(f"Unknown citation IDs: {invalid}")
                missing = [x for x in change.citation_ids if x not in allowed]
                if missing:
                    raise ValueError(f"Citations not in this query's retrieved set: {missing}")
            return note
        except (ValidationError, ValueError) as exc:
            last_error = str(exc)
            messages.extend([
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Repair the complete JSON. Exact validation feedback: {last_error}. Provide at least three changes and cite only IDs in the evidence."},
            ])
    raise RuntimeError(f"Grounded note failed after 3 attempts: {last_error}")

if __name__ == "__main__":
    Path("outputs").mkdir(exist_ok=True)
    Path("traces").mkdir(exist_ok=True)
    queries = [
        "How are user roles and workspace permissions managed?",
        "What is the password and session security policy?",
        "How are invoices and billing deadlines handled?",
        "How are stock adjustments recorded and audited?",
        "What is the audit log retention period?",
    ]
    retrieval = []
    for query in queries:
        hits = retrieve(query)
        retrieval.append({"query": query, "hits": [{"id": cid, "text": txt, "score": score} for cid, txt, score in hits]})
    Path("outputs/retrieval_evidence.json").write_text(json.dumps(retrieval, indent=2), encoding="utf-8")
    invented = "MADE-UP#0"
    rejected = verify_citations([invented])
    if not rejected:
        raise AssertionError("Invented citation was not rejected")
    Path("outputs/invented_citation_rejection.json").write_text(json.dumps({"invented": invented, "rejected": rejected, "hard_failure": True}, indent=2), encoding="utf-8")
    notes, trace = [], []
    for index in range(30):
        query = queries[index % len(queries)]
        hits = retrieve(query)
        note = generate_grounded_note(query, hits)
        notes.append({"query": query, **note.model_dump()})
        trace.append({"sample": index+1, "query": query, "retrieved_ids": [cid for cid, _txt, _score in hits], "accepted_note": note.model_dump(), "citation_validation": "passed"})
        print(f"Grounded note {index+1}/30 completed")
    Path("outputs/grounded_notes.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
    Path("traces/grounding_trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print("Grounding completed. All citations passed validation.")
