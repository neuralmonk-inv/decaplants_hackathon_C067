"""Open-source Phoenix traces for the plant file.

Spans follow the OpenInference kinds: the question is a chain, the query
vectors are an embedding, Qdrant is a retriever, and each workflow step is a
chain under one agent span. Nothing here calls a language model. If Phoenix
is not running, the export times out in the background and the decision still
finishes.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager

from decaos.paths import ROOT

PROJECT = "decaos-dp7"
UI = os.environ.get("PHOENIX_UI_URL", "http://127.0.0.1:6006")

_READY = False


class _Quiet:
    def set_attribute(self, *_args, **_kwargs):
        return None

    def get_span_context(self):
        return None

    def record_exception(self, _exc):
        return None

    def set_status(self, *_args, **_kwargs):
        return None


def setup():
    """Register a batch exporter aimed at the local Phoenix collector."""
    global _READY
    if _READY:
        return
    _READY = True
    try:
        os.environ.setdefault("PHOENIX_WORKING_DIR", str(ROOT / ".phoenix"))
        os.environ.setdefault("PHOENIX_PROJECT_NAME", PROJECT)
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from phoenix.otel import HTTPSpanExporter
        from phoenix.otel import PROJECT_NAME as PROJECT_ATTRIBUTE

        endpoint = _collector()
        provider = TracerProvider(resource=Resource.create({PROJECT_ATTRIBUTE: PROJECT}))
        provider.add_span_processor(
            BatchSpanProcessor(
                HTTPSpanExporter(endpoint=endpoint, timeout=1),
                schedule_delay_millis=400,
                export_timeout_millis=1200,
            )
        )
        trace.set_tracer_provider(provider)
        # A down collector logs one error at shutdown. The decision has already been written.
        logging.getLogger("opentelemetry.exporter.otlp").setLevel(logging.CRITICAL)
    except Exception:
        return


@contextmanager
def span(name, kind):
    """Open one span. A missing library or a down collector does not raise."""
    setup()
    try:
        from opentelemetry import trace
        from opentelemetry.trace import Status, StatusCode

        tracer = trace.get_tracer("decaos")
    except Exception:
        yield _Quiet()
        return
    with tracer.start_as_current_span(name) as current:
        note(current, **{"openinference.span.kind": kind})
        try:
            yield current
        except Exception as exc:
            try:
                current.record_exception(exc)
                current.set_status(Status(StatusCode.ERROR, str(exc)))
            except Exception:
                pass
            raise


def note(current, **fields):
    for key, value in fields.items():
        if value is None:
            continue
        try:
            current.set_attribute(key, value)
        except Exception:
            continue


def documents(current, hits):
    """OpenInference retrieval documents, one flattened record per hit."""
    for index, hit in enumerate(hits):
        prefix = f"retrieval.documents.{index}.document"
        note(
            current,
            **{
                f"{prefix}.content": (hit.get("text") or "")[:1200],
                f"{prefix}.id": hit.get("title") or "",
                f"{prefix}.score": float(hit.get("score") or 0.0),
                f"{prefix}.metadata": json.dumps(
                    {"layer": hit.get("layer") or "", "source": hit.get("source") or ""}
                ),
            },
        )


def trace_id(current):
    try:
        context = current.get_span_context()
    except Exception:
        return None
    if context is None or not getattr(context, "is_valid", False):
        return None
    return format(context.trace_id, "032x")


def _collector():
    raw = os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "http://127.0.0.1:6006").rstrip("/")
    if raw.endswith("/v1/traces"):
        return raw
    return raw + "/v1/traces"
