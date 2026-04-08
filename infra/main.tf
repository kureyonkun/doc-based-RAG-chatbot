terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ---------- S3: Knowledge Base ----------

resource "aws_s3_bucket" "knowledge_base" {
  bucket = var.s3_bucket_name
}

# Upload all knowledge base files to S3.
# The chat handler Lambda reads these directly at query time via function calling.
resource "aws_s3_object" "kb_files" {
  for_each = fileset("${var.knowledge_base_path}", "**/*.md")

  bucket = aws_s3_bucket.knowledge_base.id
  key    = each.value
  source = "${var.knowledge_base_path}/${each.value}"
  etag   = filemd5("${var.knowledge_base_path}/${each.value}")
}

# ---------- IAM ----------

data "aws_iam_role" "lab_role" {
  name = "LabRole"
}

# ---------- Lambda: Chat Handler (API Gateway → function calling → S3 → LLM) ----------

resource "aws_lambda_function" "chat_handler" {
  function_name = var.lambda_function_name
  role          = data.aws_iam_role.lab_role.arn
  handler       = "chat_handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 60
  memory_size   = 256

  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)

  environment {
    variables = {
      S3_BUCKET_NAME  = aws_s3_bucket.knowledge_base.id
      OPENAI_API_KEY  = var.openai_api_key
      OPENAI_API_BASE = var.openai_api_base
    }
  }
}

# ---------- API Gateway ----------

resource "aws_apigatewayv2_api" "chat_api" {
  name          = "is215-chat-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["POST", "OPTIONS"]
    allow_headers = ["Content-Type"]
    max_age       = 3600
  }
}

resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id                 = aws_apigatewayv2_api.chat_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.chat_handler.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "chat_route" {
  api_id    = aws_apigatewayv2_api.chat_api.id
  route_key = "POST /chat"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

resource "aws_apigatewayv2_stage" "prod" {
  api_id      = aws_apigatewayv2_api.chat_api.id
  name        = "prod"
  auto_deploy = true
}

resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.chat_handler.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.chat_api.execution_arn}/*/*"
}
