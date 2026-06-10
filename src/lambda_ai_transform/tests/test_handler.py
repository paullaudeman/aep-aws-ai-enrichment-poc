import json

from src import handler as h


class _FakeBody:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw


def _claude_response(payload: dict):
    return {"body": _FakeBody(payload)}, 0.01


def test_lambda_handler_ignores_unexpected_events():
    result = h.lambda_handler({"source": "some.other.source", "detail-type": "noise"}, None)
    assert result == {"status": "ignored"}


def test_call_claude_parses_valid_model_output(monkeypatch):
    monkeypatch.setenv("MODEL_ID", "anthropic.claude-haiku-4-5-20251001-v1:0")
    records = [{"correlation_id": "f1:0", "notes": "bill is too high"}]
    enriched_payload = [
        {
            "correlation_id": "f1:0",
            "notes": "bill is too high",
            "ai_summary": "Customer disputes a high bill",
            "risk_score": 7,
            "intent_label": "billing",
            "ai_timestamp": "2026-06-10T12:00:00+00:00",
        }
    ]
    model_output = {"content": [{"text": json.dumps(enriched_payload)}]}
    monkeypatch.setattr(
        h, "_invoke_bedrock_with_retry", lambda model_id, payload, **kw: _claude_response(model_output)
    )

    enriched = h._call_claude(records)

    assert len(enriched) == 1
    assert enriched[0]["intent_label"] == "billing"
    assert enriched[0]["risk_score"] == 7
    # Original fields must survive enrichment
    assert enriched[0]["correlation_id"] == "f1:0"


def test_call_claude_falls_back_on_invalid_json(monkeypatch):
    monkeypatch.setenv("MODEL_ID", "anthropic.claude-haiku-4-5-20251001-v1:0")
    records = [{"correlation_id": "f1:0"}, {"correlation_id": "f1:1"}]
    model_output = {"content": [{"text": "Sorry, here is a summary instead of JSON."}]}
    monkeypatch.setattr(
        h, "_invoke_bedrock_with_retry", lambda model_id, payload, **kw: _claude_response(model_output)
    )

    enriched = h._call_claude(records)

    assert len(enriched) == 2
    for r in enriched:
        assert r["ai_summary"] == "Enrichment failed"
        assert r["risk_score"] is None
        # Fallback timestamp must be a real ISO-8601 timestamp, not a placeholder
        assert r["ai_timestamp"].startswith("20")
        assert "T" in r["ai_timestamp"]


def test_call_bedrock_rejects_unknown_backend(monkeypatch):
    monkeypatch.setattr(h, "MODEL_BACKEND", "watson")
    try:
        h._call_bedrock([])
        assert False, "expected ValueError for unsupported backend"
    except ValueError as e:
        assert "Unsupported MODEL_BACKEND" in str(e)
