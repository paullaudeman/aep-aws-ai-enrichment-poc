###################################
# Common IAM Role for all Lambdas #
###################################

resource "aws_iam_role" "lambda_role" {
  name = "aep_poc_lambda_role"

  assume_role_policy = <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

  tags = {
    Project = var.project_tag
  }
}

##########
# POLICY #
##########

resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}


resource "aws_iam_role_policy_attachment" "lambda_put_events" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEventBridgeFullAccess"
}

resource "aws_iam_role_policy_attachment" "lambda_bedrock_full_access" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonBedrockFullAccess"
}


#####################################
# Scoped S3 + EventBridge IAM Policy
#####################################

resource "aws_iam_role_policy" "lambda_scoped_policy" {
  name = "aep_poc_lambda_scoped_policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      # Ingest Lambda: read landing bucket, write batches to REF bucket
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.input_bucket_name}",
          "arn:aws:s3:::${var.input_bucket_name}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.ref_bucket_name}",
          "arn:aws:s3:::${var.ref_bucket_name}/batches/*"
        ]
      },

      # AI Lambda: read batches, write enriched results
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.ref_bucket_name}",
          "arn:aws:s3:::${var.ref_bucket_name}/batches/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.ref_bucket_name}",
          "arn:aws:s3:::${var.ref_bucket_name}/ai-output/*"
        ]
      },

      # Persist Lambda: read enriched records, write final persisted output
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.ref_bucket_name}",
          "arn:aws:s3:::${var.ref_bucket_name}/ai-output/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.output_bucket_name}",
          "arn:aws:s3:::${var.output_bucket_name}/persisted/*"
        ]
      },

      # Allow PutEvents for ingest + AI lambdas
      {
        Effect = "Allow"
        Action = [
          "events:PutEvents"
        ]
        Resource = "*"
      }
    ]
  })
}

#########################
# Ingest Lambda         #
#########################

resource "aws_lambda_function" "lambda_ingest" {
  function_name = "aep_poc_lambda_ingest"
  role          = aws_iam_role.lambda_role.arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"

  filename         = "../lambda_ingest/package.zip"
  source_code_hash = filebase64sha256("../lambda_ingest/package.zip")

  environment {
    variables = {
      BATCH_SIZE     = "1000"
      REF_BUCKET     = aws_s3_bucket.processed_bucket.bucket
      EVENT_BUS_NAME = aws_cloudwatch_event_bus.aep_poc_bus.name
    }
  }

  tags = {
    Project = var.project_tag
  }
}

###########################
# AI Transform Lambda     #
###########################

resource "aws_lambda_function" "lambda_ai_transform" {
  function_name = "aep_poc_lambda_ai"
  role          = aws_iam_role.lambda_role.arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"

  filename         = "../lambda_ai_transform/package.zip"
  source_code_hash = filebase64sha256("../lambda_ai_transform/package.zip")

  environment {
    variables = {
      REF_BUCKET                 = aws_s3_bucket.processed_bucket.bucket
      EVENT_BUS_NAME             = aws_cloudwatch_event_bus.aep_poc_bus.name
      MAX_RECORDS_PER_MODEL_CALL = "100"
      MODEL_BACKEND              = var.model_backend
      MODEL_ID                   = var.model_id
    }
  }

  tags = {
    Project = var.project_tag
  }
}

variable "model_backend" {
  description = "AI model backend to use: claude or granite"
  type        = string
  default     = "claude"
}

###########################
# Persist Lambda          #
###########################

resource "aws_lambda_function" "lambda_persist" {
  function_name = "aep_poc_lambda_persist"
  role          = aws_iam_role.lambda_role.arn
  handler       = "handler.lambda_handler"
  runtime       = "python3.12"

  filename         = "../lambda_persist/package.zip"
  source_code_hash = filebase64sha256("../lambda_persist/package.zip")

  environment {
    variables = {
      OUTPUT_BUCKET = aws_s3_bucket.processed_bucket.bucket
      REF_BUCKET    = aws_s3_bucket.processed_bucket.bucket
    }
  }

  tags = {
    Project = var.project_tag
  }
}
