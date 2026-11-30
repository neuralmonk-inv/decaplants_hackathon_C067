"""Local RAG over the plant file.

Dense vectors are BGE-small. Sparse vectors are BM25. Qdrant fuses them
with reciprocal rank. The answer is made of sentences from the retrieved
passages, with the passage numbered. No language-model call and no network
after the embedding weights are cached. Each question is a Phoenix trace:
the chain, the embedding, and the Qdrant retrieval. `run.py` does not import
this module.
"""

from __future__ import annotations

import json
import re
import threading
import uuid
from pathlib import Path

from qdrant_client import QdrantClient, models

from decaos.clean import load_pack
from decaos.heat import evaluate
from decaos.model import ProcessModel, predict_holdouts
from decaos.observe import UI, documents, note, span, trace_id
from decaos.paths import DATA, DOCS, ROOT, SUBMISSION

COLLECTION = "dp7"
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
SPARSE_MODEL = "Qdrant/bm25"
DENSE_SIZE = 384
STORE = DATA / "qdrant"

_LOCK = threading.Lock()
_STATE = {"client": None, "dense": None, "sparse": None}

_STOP = {
    "the", "and", "for", "did", "why", "what", "how", "with", "this", "that",
    "from", "into", "about", "have", "was", "were", "are", "not", "but", "its",
    "has", "had", "you", "your", "does", "done", "than", "then", "when", "where",
    "which", "who", "whom", "can", "could", "would", "should", "will", "just",
    "over", "under", "after", "before", "been", "being", "also", "any", "all",
}


def corpus():
    """One chunk per note, run, or section. Short enough for a 512-token embedder."""
    docs = []
    docs.extend(_markdown_docs(DOCS, "reference"))
    memo = SUBMISSION / "memo.md"
    if memo.exists():
        docs.extend(_split_sections(memo.read_text(encoding="utf-8"), _rel(memo), "decision", on_bold=True))
    recipe = SUBMISSION / "recommendation.json"
    if recipe.exists():
        docs.append(_recipe_doc(json.loads(recipe.read_text(encoding="utf-8"))))
    for path in sorted((DATA / "pilot_batch_records").glob("PB-*_batch_record.txt")):
        docs.extend(_pilot_docs(path))
    pack = load_pack()
    model = ProcessModel(pack)
    for run in pack["silver"]:
        docs.append(_silver_doc(run))
    for run in pack["silver"]:
        if any(run[key] is None for key in ("T", "eq_B", "solvent", "t_dose", "cat")):
            continue
        pred = model.predict(
            {
                "T": run["T"],
                "eq_B": run["eq_B"],
                "solvent": run["solvent"],
                "t_dose": run["t_dose"],
                "cat": run["cat"],
                "T_max": run.get("T_max"),
            },
            run["fidelity"] if run["fidelity"] in ("lab", "pilot", "plant") else "lab",
        )
        docs.append(_gold_doc(run, pred))
    for row in predict_holdouts(model, pack["holdouts"]):
        docs.append(_holdout_doc(row))
    return [doc for doc in docs if doc["text"].strip()]


def index_client(client, docs=None):
    docs = list(docs if docs is not None else corpus())
    dense_model, sparse_model = _models()
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config={
            "dense": models.VectorParams(size=DENSE_SIZE, distance=models.Distance.COSINE),
        },
        sparse_vectors_config={
            "sparse": models.SparseVectorParams(modifier=models.Modifier.IDF),
        },
    )
    texts = [doc["text"] for doc in docs]
    dense_vectors = list(dense_model.embed(texts))
    sparse_vectors = list(sparse_model.embed(texts))
    points = []
    for doc, dense, sparse in zip(docs, dense_vectors, sparse_vectors):
        if len(dense) != DENSE_SIZE:
            raise RuntimeError(f"{DENSE_MODEL} returned {len(dense)} dimensions, expected {DENSE_SIZE}")
        points.append(
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc['source']}|{doc['title']}|{doc['text'][:48]}")),
                vector={
                    "dense": dense.tolist(),
                    "sparse": _sparse(sparse),
                },
                payload=doc,
            )
        )
    client.upsert(COLLECTION, points=points)
    return len(points)


def ask(question, layer=None, client=None):
    question = (question or "").strip()
    if not question:
        raise ValueError("Ask a question about the plant file.")
    if layer is not None and layer not in ("bronze", "silver", "gold", "decision", "reference"):
        raise ValueError("Layer must be bronze, silver, gold, decision, or reference.")
    with span("ask", "CHAIN") as current:
        note(current, **{"input.value": question, "input.mime_type": "text/plain"})
        if layer:
            note(current, **{"metadata.layer": layer})
        own_client = client is None
        client = client or _open()
        if own_client and _needs_index(client):
            index_client(client)
        with span("embed question", "EMBEDDING") as embedded:
            note(
                embedded,
                **{
                    "embedding.model_name": DENSE_MODEL,
                    "input.value": question,
                    "embedding.embeddings.0.embedding.text": question,
                    "metadata.sparse_model": SPARSE_MODEL,
                },
            )
            dense_model, sparse_model = _models()
            dense_query = next(iter(dense_model.query_embed([question]))).tolist()
            sparse_query = _sparse(next(iter(sparse_model.query_embed([question]))))
        query_filter = None
        if layer:
            query_filter = models.Filter(
                must=[models.FieldCondition(key="layer", match=models.MatchValue(value=layer))]
            )
        with span("qdrant", "RETRIEVER") as retrieved:
            note(retrieved, **{"input.value": question, "metadata.collection": COLLECTION})
            found = client.query_points(
                collection_name=COLLECTION,
                prefetch=[
                    models.Prefetch(query=dense_query, using="dense", limit=20, filter=query_filter),
                    models.Prefetch(query=sparse_query, using="sparse", limit=20, filter=query_filter),
                ],
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                query_filter=query_filter,
                limit=6,
                with_payload=True,
            )
            dense_found = client.query_points(
                collection_name=COLLECTION,
                query=dense_query,
                using="dense",
                query_filter=query_filter,
                limit=1,
                with_payload=False,
            )
            hits = []
            for point in found.points:
                payload = point.payload or {}
                hits.append(
                    {
                        "title": payload.get("title") or "Passage",
                        "layer": payload.get("layer") or "",
                        "source": payload.get("source") or "",
                        "text": payload.get("text") or "",
                        "score": round(float(point.score), 4),
                    }
                )
            documents(retrieved, hits)
            note(retrieved, **{"output.value": "; ".join(hit["title"] for hit in hits)})
        dense_score = float(dense_found.points[0].score) if dense_found.points else 0.0
        answer, used = _compose(question, hits, dense_score)
        citations = []
        for hit in used:
            excerpt = re.sub(r"\s+", " ", hit["text"]).strip()
            if len(excerpt) > 420:
                excerpt = excerpt[:417].rstrip() + "…"
            citations.append({**hit, "text": excerpt})
        note(
            current,
            **{
                "output.value": answer,
                "output.mime_type": "text/plain",
                "metadata.collection": COLLECTION,
                "metadata.dense_score": round(dense_score, 4),
            },
        )
        traced = trace_id(current)
        return {
            "question": question,
            "answer": answer,
            "grounded": True,
            "model": DENSE_MODEL,
            "sparse": SPARSE_MODEL,
            "collection": COLLECTION,
            "chunks": client.count(COLLECTION).count,
            "dense_score": round(dense_score, 4),
            "citations": citations,
            "phoenix": UI,
            "trace_id": traced,
        }


def _needs_index(client):
    if not client.collection_exists(COLLECTION):
        return True
    return client.count(COLLECTION).count == 0


def _open():
    with _LOCK:
        if _STATE["client"] is None:
            STORE.mkdir(parents=True, exist_ok=True)
            _STATE["client"] = QdrantClient(path=str(STORE))
        return _STATE["client"]


def _models():
    with _LOCK:
        if _STATE["dense"] is None:
            from fastembed import SparseTextEmbedding, TextEmbedding

            _STATE["dense"] = TextEmbedding(model_name=DENSE_MODEL)
            _STATE["sparse"] = SparseTextEmbedding(model_name=SPARSE_MODEL)
        return _STATE["dense"], _STATE["sparse"]


def _sparse(embedding):
    return models.SparseVector(
        indices=[int(i) for i in embedding.indices],
        values=[float(v) for v in embedding.values],
    )


def _compose(question, hits, dense_score):
    if not hits:
        return "The plant file does not contain an answer to that.", []
    words = [word for word in _tokens(question) if word not in _STOP and len(word) > 2]
    covered = any(word in hit["text"].lower() for hit in hits[:3] for word in words)
    if words and not covered and dense_score < 0.45:
        return "The plant file does not contain an answer to that.", hits[:3]
    ranked = []
    for rank, hit in enumerate(hits):
        for sentence in _sentences(hit["text"]):
            cleaned = _clean(sentence)
            if len(cleaned) < 30 or ("To:" in sentence and "From:" in sentence):
                continue
            if "---" in sentence or "Knob" in sentence:
                continue
            score = _overlap(words, cleaned) + max(0, 2 - rank) * 0.25
            if not re.search(r"\d", cleaned):
                score -= 1.5
            if score <= 0:
                continue
            ranked.append((score, _focus(cleaned, words), hit))
    ranked.sort(key=lambda item: item[0], reverse=True)
    chosen = []
    seen = set()
    for _score, sentence, hit in ranked:
        key = sentence.lower()
        if key in seen:
            continue
        seen.add(key)
        chosen.append((sentence, hit))
        if len(chosen) == 3:
            break
    if not chosen:
        return "The plant file does not contain an answer to that.", hits[:3]
    used = []
    parts = []
    for sentence, hit in chosen:
        if hit not in used:
            used.append(hit)
        number = used.index(hit) + 1
        parts.append(f"{sentence} [{number}]")
    return " ".join(parts), used


def _tokens(text):
    return set(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower()))


def _overlap(words, sentence):
    haystack = sentence.lower()
    score = 0
    for word in words:
        if word not in haystack:
            continue
        score += 5 if re.fullmatch(r"[a-z]+-\d+", word) else 1
    return score


def _clean(sentence):
    sentence = re.sub(r"[#*|]+", " ", sentence)
    sentence = re.sub(r"\s+", " ", sentence)
    return sentence.strip(" -")


def _focus(sentence, words, limit=280):
    if len(sentence) <= limit:
        return sentence
    lower = sentence.lower()
    positions = [lower.find(word) for word in words if word in lower]
    positions = [pos for pos in positions if pos >= 0]
    start = max(0, (min(positions) if positions else 0) - 60)
    snippet = sentence[start : start + limit]
    if start > 0:
        snippet = snippet.split(" ", 1)[-1]
    if start + limit < len(sentence) and " " in snippet:
        snippet = snippet.rsplit(" ", 1)[0]
    return snippet.strip()


def _sentences(text):
    flat = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", flat)
    return [part.strip() for part in parts if len(part.strip()) > 30]


def _markdown_docs(directory: Path, layer):
    docs = []
    for path in sorted(directory.glob("*.md")):
        docs.extend(_split_sections(path.read_text(encoding="utf-8"), _rel(path), layer, on_bold=False))
    return docs


def _split_sections(text, source, layer, on_bold):
    pattern = r"\n(?=\*\*[^*]+\*\*)" if on_bold else r"\n(?=#{1,3} )"
    docs = []
    for part in re.split(pattern, text):
        part = part.strip()
        if len(part) < 40:
            continue
        first = part.splitlines()[0].lstrip("#").strip().strip("*")
        title = first[:80] or source
        for index, chunk in enumerate(_windows(part)):
            docs.append(
                {
                    "title": title if index == 0 else f"{title} ({index + 1})",
                    "layer": layer,
                    "source": source,
                    "text": chunk,
                }
            )
    return docs


def _windows(text, size=1400, overlap=180):
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        return []
    chunks = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) + 1 > size:
            chunks.append(current)
            current = current[-overlap:] + "\n" + paragraph
        else:
            current = f"{current}\n{paragraph}".strip()
    if current:
        chunks.append(current)
    return chunks


def _pilot_docs(path: Path):
    text = path.read_text(encoding="utf-8")
    run = path.name.split("_")[0]
    source = _rel(path)
    head, _, rest = text.partition("TEMPERATURE LOG")
    ipc_at = rest.find("IPC")
    result = rest[ipc_at:].strip() if ipc_at >= 0 else ""
    docs = [
        {
            "title": f"{run} charge sheet",
            "layer": "bronze",
            "source": source,
            "text": f"{run} pilot batch record, as written.\n{head.strip()}",
        }
    ]
    if result:
        docs.append(
            {
                "title": f"{run} result and remarks",
                "layer": "bronze",
                "source": source,
                "text": f"{run} end of batch.\n{result}",
            }
        )
    return docs


def _silver_doc(run):
    flags = ", ".join(run["flags"]) if run["flags"] else "none"
    fit = "in the fit" if run["include_in_fit"] else "out of the fit"
    return {
        "title": f"{run['run_id']} silver",
        "layer": "silver",
        "source": "silver",
        "text": (
            f"Silver {run['run_id']} ({run['fidelity']}, {fit}) returned yield {_num(run['yield_pct'])}% "
            f"and impurity I {_num(run['impurity_pct'])} area% at {_num(run['T'])} °C, {_num(run['eq_B'])} eq, "
            f"{_num(run['solvent'])} L/kg, dose {_num(run['t_dose'])} h, {_num(run['cat'])} mol%. "
            f"Peak temperature was {_num(run['T_max'])} °C and palladium was {_num(run['pd_ppm'])} ppm. "
            f"Flags: {flags}. {run['note']}"
        ),
    }


def _gold_doc(run, pred):
    cost = "not a plant batch" if pred["cost_eur_per_kg"] is None else f"€{pred['cost_eur_per_kg']}/kg"
    passed = "passes every gate" if pred["all_pass"] else "does not pass every gate"
    return {
        "title": f"{run['run_id']} gold",
        "layer": "gold",
        "source": "gold",
        "text": (
            f"Gold score for {run['run_id']} at {pred['scale']} scale {passed}. "
            f"Effective temperature {pred['T_eff']} °C, overshoot {pred['overshoot_C']} °C, "
            f"cooling margin {pred['cooling_margin_kW']} kW, "
            f"MTSR {pred['mtsr_C']} °C, dose heat {pred['q_dose_kW']} kW, "
            f"cooling capacity {pred['q_cool_kW']} kW. "
            f"Predicted yield {pred['yield_pct']}% ({pred['yield_lo90']}–{pred['yield_hi90']}), "
            f"impurity I {pred['impurity_pct']} ({pred['impurity_lo90']}–{pred['impurity_hi90']}), "
            f"palladium {pred['pd_ppm']} ppm (upper {pred['pd_hi90']}). Cost {cost}."
        ),
    }


def _holdout_doc(row):
    return {
        "title": f"{row['id']} holdout",
        "layer": "gold",
        "source": "gold/holdouts",
        "text": (
            f"Holdout {row['id']} is a plant condition to predict, not a batch that ran. "
            f"Temperature {row['T']} °C, B {row['eq_B']} eq, solvent {row['solvent']} L/kg, "
            f"dose {row['t_dose']} h, catalyst {row['cat']} mol%. "
            f"Effective temperature {row['T_eff']} °C, overshoot {row['overshoot_C']} °C, "
            f"MTSR {row['mtsr_C']} °C. "
            f"Predicted yield {row['yield_pct']}% ({row['yield_lo90']}–{row['yield_hi90']}), "
            f"impurity I {row['impurity_pct']} ({row['impurity_lo90']}–{row['impurity_hi90']})."
        ),
    }


def _recipe_doc(payload):
    recipe = payload["plant_recipe_R401"]
    out = payload["predicted_plant_outcome"]
    lost = evaluate("plant", recipe)
    return {
        "title": "Signed R-401 recipe",
        "layer": "decision",
        "source": _rel(SUBMISSION / "recommendation.json"),
        "text": (
            f"The signed R-401 recipe is {recipe['T']} °C, {recipe['eq_B']} eq of B, "
            f"{recipe['solvent']} L/kg, a {recipe['t_dose']} h dose and {recipe['cat']} mol% Pd. "
            f"Predicted yield is {out['yield_pct']}% "
            f"({out['yield_pct_90pi'][0]}–{out['yield_pct_90pi'][1]}), "
            f"impurity I {out['impurity_pct']} area% ({out['impurity_pct_90pi'][0]}–{out['impurity_pct_90pi'][1]}), "
            f"cost €{out['cost_eur_per_kg']}/kg, PMI {out['pmi']}. "
            f"If cooling is lost, the B still unreacted can take this signed charge to {lost['mtsr_C']:.0f} °C. "
            f"{payload['one_line_rationale']}"
        ),
    }


def _num(value):
    if value is None:
        return "unknown"
    if isinstance(value, float):
        return f"{value:.4g}"
    return value


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def main():
    STORE.mkdir(parents=True, exist_ok=True)
    client = QdrantClient(path=str(STORE))
    count = index_client(client)
    print(f"Indexed {count} passages into Qdrant collection {COLLECTION} at {STORE}")
    client.close()


if __name__ == "__main__":
    main()
