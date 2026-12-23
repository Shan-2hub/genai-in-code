import json
from pathlib import Path
import pandas as pd

if __name__ == "__main__":
    notes_path = Path("outputs/grounded_notes.json")
    if not notes_path.exists():
        raise SystemExit("Run grounding.py first to create outputs/grounded_notes.json")
    notes = json.loads(notes_path.read_text(encoding="utf-8"))
    corpus = {}
    for path in sorted(Path("corpus").glob("*.txt")):
        corpus[f"{path.stem}#0"] = path.read_text(encoding="utf-8")
    rows = []
    for note_index, note in enumerate(notes, 1):
        for claim_index, change in enumerate(note.get("changes", []), 1):
            citations = change.get("citation_ids", [])
            evidence = "\n\n".join(f"{cid}: {corpus.get(cid, '[CITATION NOT FOUND IN CORPUS EXPORT]')}" for cid in citations)
            rows.append({
                "note_id": note_index,
                "claim_id": f"N{note_index:02}-C{claim_index:02}",
                "claim": change.get("text", ""),
                "citation_ids": ";".join(citations),
                "cited_evidence": evidence,
                "label": "",
                "reviewer_reason": "",
            })
    Path("outputs").mkdir(exist_ok=True)
    target = Path("outputs/hallucination_labels.xlsx")
    pd.DataFrame(rows).to_excel(target, index=False)
    print(f"Created {len(rows)} claims for evidence review: {target}")
    print("Label each as supported, unsupported, or contradicted after comparing the cited text.")
