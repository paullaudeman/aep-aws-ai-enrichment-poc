###############################################
# EventBridge Rule: Ingest → AI Transform
###############################################

resource "aws_cloudwatch_event_rule" "ingest_to_ai_rule" {
  name           = "aep-poc-ingest-to-ai"
  description    = "Routes ingest batch S3 references to AI transform lambda"
  event_bus_name = aws_cloudwatch_event_bus.aep_poc_bus.name

  event_pattern = <<EOF
{
  "source": ["aep.poc.ingest"],
  "detail-type": ["ingest.batch"]
}
EOF
}

resource "aws_cloudwatch_event_target" "ingest_to_ai_target" {
  rule           = aws_cloudwatch_event_rule.ingest_to_ai_rule.name
  event_bus_name = aws_cloudwatch_event_bus.aep_poc_bus.name
  arn            = aws_lambda_function.lambda_ai_transform.arn
}

resource "aws_lambda_permission" "allow_eventbridge_ai" {
  statement_id  = "AllowExecutionFromEventBridgeAI"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.lambda_ai_transform.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.ingest_to_ai_rule.arn
}
