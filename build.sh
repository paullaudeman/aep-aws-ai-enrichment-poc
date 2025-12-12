#!/usr/bin/env bash
set -e

echo "Building lambda_ingest..."
cd src/lambda_ingest
rm -f package.zip
uv sync --no-dev
cd src
zip -r ../package.zip .
cd ../../..

echo "Building lambda_ai_transform..."
cd src/lambda_ai_transform
rm -f package.zip
uv sync --no-dev
cd src
zip -r ../package.zip .
cd ../../..

echo "Building lambda_persist..."
cd src/lambda_persist
rm -f package.zip
uv sync --no-dev
cd src
zip -r ../package.zip .
cd ../../..