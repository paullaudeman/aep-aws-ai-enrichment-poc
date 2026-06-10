import os
import json
from datetime import datetime, timezone
from typing import List, Dict, Any

import boto3
import time

MODEL_BACKEND = os.getenv("MODEL_BACKEND", "claude").lower()
bedrock = boto3.client("bedrock-runtime")

s3 = boto3.client("s3")
eventbridge = boto3.client("events")

EVENT_BUS_NAME = os.environ.get("EVENT_BUS_NAME", "aep-poc-bus")
MAX_RECORDS_PER_MODEL_CALL = int(os.environ.get("MAX_RECORDS_PER_MODEL_CALL", "100"))

def _invoke_bedrock_with_retry(
    model_id: str,
    payload: Dict[str, Any],
    content_type: str = "application/json",
    accept: str = "application/json",
    retries: int = 3,
    delay: float = 1.0,
):
    """
    Thin wrapper around bedrock.invoke_model with basic retry on 429s.

    model_id   – Bedrock modelId (e.g., anthropic.claude-3-haiku-20240307-v1:0)
    payload    – JSON-serialisable payload sent as the body
    """
    for attempt in range(1, retries + 1):
        try:
            start = time.time()
            response = bedrock.invoke_model(
                modelId=model_id,
                body=json.dumps(payload),
                contentType=content_type,
                accept=accept,
            )
            elapsed = time.time() - start
            return response, elapsed
        except Exception as e:
            # Handle throttling / cold start 429s with simple backoff
            msg = str(e)
            if "429" in msg and attempt < retries:
                print(f"DEBUG: Bedrock 429 received on attempt {attempt} for model {model_id}. Backing off {delay}s and retrying...")
                time.sleep(delay)
                delay *= 2
                continue
            raise

def _load_batch_from_s3(bucket: str, key: str) -> Dict[str, Any]:
    obj = s3.get_object(Bucket=bucket, Key=key)
    body = obj["Body"].read().decode("utf-8")
    return json.loads(body)

def _call_claude(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    print(f"DEBUG: Calling Claude model with {len(records)} records.")
    prompt = (
        "You are an AI enrichment engine used in a data pipeline.\n"
        "Given the input records, return ONLY a JSON array of enriched records.\n\n"
        "For each record, add the following fields:\n"
        "- ai_summary: a concise one-sentence description\n"
        "- risk_score: integer 0–10\n"
        "- intent_label: choose from [\"billing\",\"service\",\"outage\",\"general\"]\n"
        "- ai_timestamp: an ISO-8601 timestamp you generate\n\n"
        "Rules:\n"
        "- You MUST output valid JSON.\n"
        "- You MUST NOT output explanations, commentary, or additional text.\n"
        "- You MUST preserve the original record fields.\n"
        "- If values are missing, leave them null.\n\n"
        "Input Records:\n<<<\n"
        f"{json.dumps(records)}\n>>>\n\n"
        "Output ONLY the JSON array."
    )

    model_id = os.environ["MODEL_ID"]
    # Anthropic models on Bedrock use the messages API schema,
    # not the Titan-style inputText/outputText contract.
    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": prompt}],
    }

    response, elapsed = _invoke_bedrock_with_retry(model_id, payload)
    data = json.loads(response["body"].read())
    content = data.get("content") or []
    output_text = content[0].get("text", "") if content else str(data)
    print(f"DEBUG: Claude response length: {len(output_text)} characters.")
    print(f"Claude call took {elapsed:.3f}s using model {model_id}")

    prompt_tokens = len(prompt.split())
    response_tokens = len(output_text.split())
    print(f"Claude token estimate ~ prompt={prompt_tokens}, response={response_tokens}")

    try:
        enriched = json.loads(output_text)
        if not isinstance(enriched, list):
            raise ValueError("Model output is not a JSON array.")
        for r in enriched:
            if not isinstance(r, dict):
                raise ValueError("Model returned non-object entries in array.")
    except Exception:
        print("Claude returned invalid JSON, wrapping fallback.")
        enriched = []
        for r in records:
            r["ai_summary"] = "Enrichment failed"
            r["risk_score"] = None
            r["intent_label"] = None
            r["ai_timestamp"] = datetime.now(timezone.utc).isoformat()
            enriched.append(r)

    print(f"DEBUG: Claude finished processing {len(enriched)} records.")
    return enriched

def _call_granite(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    print(f"DEBUG: Calling Granite model with {len(records)} records.")
    prompt = (
        "You are an AI enrichment engine used in a data pipeline.\n"
        "Return ONLY a JSON array of enriched records.\n\n"
        "For each record, add the following fields:\n"
        "- ai_summary: a concise one-sentence description\n"
        "- risk_score: integer 0–10\n"
        "- intent_label: choose from [\"billing\",\"service\",\"outage\",\"general\"]\n"
        "- ai_timestamp: an ISO-8601 timestamp you generate\n\n"
        "Rules:\n"
        "- MUST output valid JSON ONLY.\n"
        "- MUST NOT output commentary.\n"
        "- MUST preserve all original fields.\n"
        "- If values are missing, leave them null.\n\n"
        "Input Records:\n<<<\n"
        f"{json.dumps(records)}\n>>>\n\n"
        "Output ONLY the JSON array.\nJSON:"
    )

    model_id = os.environ["MODEL_ID"]
    payload = {
        "inputText": prompt
    }

    response, elapsed = _invoke_bedrock_with_retry(model_id, payload)
    data = json.loads(response["body"].read())
    output_text = data.get("outputText") or str(data)
    print(f"DEBUG: Granite response length: {len(output_text)} characters.")
    print(f"Granite call took {elapsed:.3f}s using model {model_id}")

    prompt_tokens = len(prompt.split())
    response_tokens = len(output_text.split())
    print(f"Granite token estimate ~ prompt={prompt_tokens}, response={response_tokens}")

    try:
        enriched = json.loads(output_text)
        if not isinstance(enriched, list):
            raise ValueError("Model output is not a JSON array.")
        for r in enriched:
            if not isinstance(r, dict):
                raise ValueError("Model returned non-object entries in array.")
    except Exception:
        print("Granite returned invalid JSON, wrapping fallback.")
        enriched = []
        for r in records:
            r["ai_summary"] = "Enrichment failed"
            r["risk_score"] = None
            r["intent_label"] = None
            r["ai_timestamp"] = datetime.now(timezone.utc).isoformat()
            enriched.append(r)

    print(f"DEBUG: Granite finished processing {len(enriched)} records.")
    return enriched

def _call_bedrock(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if MODEL_BACKEND == "claude":
        return _call_claude(records)
    elif MODEL_BACKEND == "granite":
        return _call_granite(records)
    else:
        raise ValueError(f"Unsupported MODEL_BACKEND value: {MODEL_BACKEND}")

def _emit_reference_event(ref: Dict[str, str], batch_metadata: Dict[str, str]):
    entry = {
        "Source": "aep.poc.ai",
        "DetailType": "transform.record",
        "Detail": json.dumps({
            "record_ref": ref,
            "batch_id": batch_metadata["batch_id"],
            "file_id": batch_metadata["file_id"]
        }),
        "EventBusName": EVENT_BUS_NAME,
    }
    return entry

def _write_enriched_record_to_s3(record: Dict[str, Any]) -> Dict[str, str]:
    key = f"ai-output/{record['correlation_id']}.json"
    s3.put_object(
        Bucket=os.environ["REF_BUCKET"],
        Key=key,
        Body=json.dumps(record)
    )
    return {"s3_bucket": os.environ["REF_BUCKET"], "s3_key": key}

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    # Guard: only process expected EventBridge transform.record events
    if event.get("source") != "aep.poc.ai" or event.get("detail-type") != "transform.record":
        print("[SKIP] Unexpected or malformed event received, ignoring:", event)
        return {"status": "ignored"}
    detail = event.get("detail", {})
    bucket = detail.get("s3_bucket")
    key    = detail.get("s3_key")

    if not bucket or not key:
        raise ValueError("AI Lambda invoked without s3_bucket or s3_key reference.")

    print(f"AI-transform: loading batch from s3://{bucket}/{key}")
    batch = _load_batch_from_s3(bucket, key)

    batch_id = batch["batch_id"]
    file_id  = batch["file_id"]
    records  = batch["records"]

    total = len(records)
    print(f"AI-transform: batch {batch_id} with {total} records")

    enriched_events: List[Dict[str, Any]] = []

    for i in range(0, total, MAX_RECORDS_PER_MODEL_CALL):
        chunk = records[i:i + MAX_RECORDS_PER_MODEL_CALL]
        print(f"Calling Bedrock for records {i+1} to {i+len(chunk)} of {total}")
        enriched_chunk = _call_bedrock(chunk)

        for enriched_record in enriched_chunk:
            ref = _write_enriched_record_to_s3(enriched_record)
            enriched_events.append(
                _emit_reference_event(
                    ref,
                    {"batch_id": batch_id, "file_id": file_id}
                )
            )

    for j in range(0, len(enriched_events), 10):
        subset = enriched_events[j:j + 10]
        result = eventbridge.put_events(Entries=subset)
        print(f"Sent {len(subset)} events | Result: {result}")

    print(f"AI-transform completed: {len(enriched_events)} enriched record refs emitted.")

    return {
        "status": "ok",
        "batch_id": batch_id,
        "records_emitted": len(enriched_events)
    }