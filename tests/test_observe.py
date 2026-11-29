"""Phoenix spans keep their OpenInference kind even when the collector is down."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from opentelemetry import trace
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from decaos.observe import setup, span


def test_chain_parents_the_retriever():
    setup()
    provider = trace.get_tracer_provider()
    memory = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(memory))
    with span("ask", "CHAIN") as current:
        current.set_attribute("input.value", "Why did PB-02 miss?")
        current.set_attribute("output.value", "peaked 92.2 C")
        with span("qdrant", "RETRIEVER") as retrieved:
            retrieved.set_attribute(
                "retrieval.documents.0.document.content",
                "PB-02 peaked at 92.2 C",
            )
            retrieved.set_attribute("retrieval.documents.0.document.score", 0.9)
    finished = {item.name: item for item in memory.get_finished_spans()}
    assert finished["ask"].attributes["openinference.span.kind"] == "CHAIN"
    assert finished["ask"].attributes["input.value"] == "Why did PB-02 miss?"
    assert finished["qdrant"].attributes["openinference.span.kind"] == "RETRIEVER"
    assert "92.2" in finished["qdrant"].attributes["retrieval.documents.0.document.content"]
    assert finished["qdrant"].parent.span_id == finished["ask"].context.span_id


if __name__ == "__main__":
    test_chain_parents_the_retriever()
    print("ok")
