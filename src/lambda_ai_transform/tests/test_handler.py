import json
from src import handler as h

def test_transform_payload_uppercases():
    detail = {"raw_payload": "hello world"}
    result = h._transform_payload(detail)
    assert result["transformed_payload"] == "HELLO WORLD"
