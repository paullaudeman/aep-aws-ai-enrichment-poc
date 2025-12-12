import os
import json
from datetime import datetime
from typing import Dict, Any

import boto3

s3 = boto3.client("s3")

OUTPUT_BUCKET = os.environ.get("OUTPUT_BUCKET")

def _load_enriched_record(bucket: str, key: str) -> Dict[str, Any]:
    obj = s3.get_object(Bucket=bucket, Key=key)
    body = obj["Body"].read().decode("utf-8")
    return json.loads(body)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    detail = event.get("detail", {})

    record_ref = detail.get("record_ref")
    batch_id   = detail.get("batch_id")
    file_id    = detail.get("file_id")

    if not record_ref:
        raise ValueError("Persist Lambda invoked without record_ref.")

    s3_bucket = record_ref["s3_bucket"]
    s3_key    = record_ref["s3_key"]

    print(f"Persist: loading enriched record from s3://{s3_bucket}/{s3_key}")

    enriched = _load_enriched_record(s3_bucket, s3_key)

    correlation_id = enriched.get("correlation_id") or "unknown"
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    out_key = f"persisted/{batch_id}/{correlation_id}_{timestamp}.json"

    s3.put_object(
        Bucket=OUTPUT_BUCKET,
        Key=out_key,
        Body=json.dumps(enriched)
    )

    print(f"Persist: wrote record {correlation_id} to s3://{OUTPUT_BUCKET}/{out_key}")

    return {
        "status": "ok",
        "batch_id": batch_id,
        "correlation_id": correlation_id,
        "output_key": out_key
    }