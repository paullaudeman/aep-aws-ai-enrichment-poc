import csv
import json
import os
import uuid
from io import StringIO
from typing import Dict, Any, List

import boto3

s3 = boto3.client("s3")
eventbridge = boto3.client("events")

EVENT_BUS_NAME   = os.environ.get("EVENT_BUS_NAME", "aep-poc-bus")
BATCH_SIZE       = int(os.environ.get("BATCH_SIZE", "1000"))
REF_BUCKET       = os.environ["REF_BUCKET"]

def _normalize_row(raw: Dict[str, Any], row_index: int, file_id: str):
    # Keep your existing normalization logic here OR a simple passthrough for now.
    # To keep this file clean and functional, use a minimal implementation:
    normalized = {k: (v or "").strip() for k, v in raw.items()}
    normalized["correlation_id"] = f"{file_id}:{row_index}"
    return normalized, []

def _write_batch_to_s3(batch: Dict[str, Any]) -> Dict[str, str]:
    key = f"batches/{batch['file_id'].replace('/', '_')}/{batch['batch_id']}.json"
    s3.put_object(
        Bucket=REF_BUCKET,
        Key=key,
        Body=json.dumps(batch)
    )
    return {"s3_bucket": REF_BUCKET, "s3_key": key}

def _publish_reference_event(ref: Dict[str, str]):
    entry = {
        "Source": "aep.poc.ingest",
        "DetailType": "ingest.batch",
        "Detail": json.dumps(ref),
        "EventBusName": EVENT_BUS_NAME,
    }
    eventbridge.put_events(Entries=[entry])

def lambda_handler(event, context):
    record = event["Records"][0]
    bucket = record["s3"]["bucket"]["name"]
    key    = record["s3"]["object"]["key"]

    file_id = f"{bucket}/{key}"
    print(f"Ingesting file: {file_id}")

    obj  = s3.get_object(Bucket=bucket, Key=key)
    data = obj["Body"].read().decode("utf-8")
    reader = csv.DictReader(StringIO(data))

    current_batch: List[Dict[str, Any]] = []
    batches_sent = 0

    for idx, row in enumerate(reader):
        normalized, errors = _normalize_row(row, idx, file_id)

        if errors:
            print(f"Invalid row {idx}: {errors}")
            continue

        current_batch.append(normalized)

        if len(current_batch) >= BATCH_SIZE:
            batch = {
                "batch_id": str(uuid.uuid4()),
                "file_id": file_id,
                "records": current_batch
            }
            ref = _write_batch_to_s3(batch)
            _publish_reference_event(ref)

            batches_sent += 1
            current_batch = []

    if current_batch:
        batch = {
            "batch_id": str(uuid.uuid4()),
            "file_id": file_id,
            "records": current_batch
        }
        ref = _write_batch_to_s3(batch)
        _publish_reference_event(ref)
        batches_sent += 1

    print(f"Sent {batches_sent} batch references to EventBridge")
    return {"status": "ok", "batches_sent": batches_sent, "file_id": file_id}