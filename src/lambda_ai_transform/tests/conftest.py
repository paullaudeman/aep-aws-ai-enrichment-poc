import os

# Lambda provides a region at runtime; local test runs need one before the
# module-level boto3 clients in handler.py are created.
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
