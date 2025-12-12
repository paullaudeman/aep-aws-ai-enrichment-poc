###############################################
# EventBridge Rule: AI → Persist
###############################################

resource "aws_cloudwatch_event_rule" "ai_to_persist_rule" {
  name           = "aep-poc-ai-to-persist"
  description    = "Routes enriched record S3 references from AI transform lambda to Persist lambda"
  event_bus_name = aws_cloudwatch_event_bus.aep_poc_bus.name

  event_pattern = <<EOF
{
  "source": ["aep.poc.ai"],
  "detail-type": ["transform.record"]
}
EOF
}

resource "aws_cloudwatch_event_target" "ai_to_persist_target" {
  rule           = aws_cloudwatch_event_rule.ai_to_persist_rule.name
  event_bus_name = aws_cloudwatch_event_bus.aep_poc_bus.name
  arn            = aws_lambda_function.lambda_persist.arn
}

resource "aws_lambda_permission" "allow_eventbridge_persist" {
  statement_id  = "AllowExecutionFromEventBridgePersist"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.lambda_persist.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.ai_to_persist_rule.arn
}
