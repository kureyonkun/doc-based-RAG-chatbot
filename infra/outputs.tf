output "api_endpoint" {
  description = "API Gateway endpoint URL — set this as window.API_ENDPOINT in frontend/js/config.js"
  value       = "${aws_apigatewayv2_stage.prod.invoke_url}/chat"
}

output "s3_bucket" {
  description = "Knowledge base S3 bucket name"
  value       = aws_s3_bucket.knowledge_base.id
}

output "chat_lambda" {
  description = "Chat handler Lambda function name"
  value       = aws_lambda_function.chat_handler.function_name
}

output "ingest_lambda" {
  description = "Ingest handler Lambda function name"
  value       = aws_lambda_function.ingest_handler.function_name
}
