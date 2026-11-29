"""The Qdrant index answers from the plant file and refuses what the file does not contain."""

import sys
from pathlib import Path

from qdrant_client import QdrantClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decaos.rag import ask, corpus, index_client


def test_retrieval_is_grounded():
    client = QdrantClient(":memory:")
    docs = corpus()
    layers = {doc["layer"] for doc in docs}
    assert {"bronze", "silver", "gold", "decision", "reference"} <= layers
    count = index_client(client, docs)
    assert count == len(docs)

    excursion = ask("Why did PB-02 miss the impurity spec?", client=client)
    blob = excursion["answer"] + " ".join(item["text"] for item in excursion["citations"])
    assert "92.2" in blob
    assert any("PB-02" in item["title"] or "PB-02" in item["source"] for item in excursion["citations"])
    assert "does not contain" not in excursion["answer"]

    duplicate = ask("What happened to the duplicate L-017?", client=client)
    assert "89" in duplicate["answer"] or any("89" in item["text"] for item in duplicate["citations"])
    assert any("L-017" in item["title"] for item in duplicate["citations"])

    signed = ask("What recipe is signed for R-401?", client=client)
    assert "74" in signed["answer"]
    assert any(item["layer"] == "decision" for item in signed["citations"])

    bronze = ask("Why did PB-02 miss the impurity spec?", layer="bronze", client=client)
    assert bronze["citations"]
    assert all(item["layer"] == "bronze" for item in bronze["citations"])

    outside = ask("Who won the 1998 world cup?", client=client)
    assert outside["answer"] == "The plant file does not contain an answer to that."
    assert excursion["trace_id"] and len(excursion["trace_id"]) == 32

    run_py = (ROOT / "run.py").read_text(encoding="utf-8")
    agent = (ROOT / "src" / "decaos" / "agent_flow.py").read_text(encoding="utf-8")
    assert "decaos.rag" not in run_py
    assert "decaos.rag" not in agent
    client.close()


if __name__ == "__main__":
    test_retrieval_is_grounded()
    print("ok")
