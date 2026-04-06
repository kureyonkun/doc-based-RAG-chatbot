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

# Upload all processed knowledge base files to S3.
# depends_on ensures the S3 notification (and thus the ingest Lambda) is fully
# set up before any files land in the bucket, so nothing is missed.
resource "aws_s3_object" "kb_files" {
  for_each = fileset("${var.knowledge_base_path}", "**/*")

  bucket = aws_s3_bucket.knowledge_base.id
  key    = each.value
  source = "${var.knowledge_base_path}/${each.value}"
  etag   = filemd5("${var.knowledge_base_path}/${each.value}")

  depends_on = [aws_s3_bucket_notification.kb_upload]
}

# ---------- IAM ----------

data "aws_iam_role" "lab_role" {
  name = "LabRole"
}

# ---------- Lambda: Chat Handler (API Gateway → RAG → LLM) ----------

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
      S3_BUCKET_NAME         = aws_s3_bucket.knowledge_base.id
      OPENAI_API_KEY         = var.openai_api_key
      OPENAI_API_BASE        = var.openai_api_base
      OPENAI_VECTOR_STORE_ID = var.openai_vector_store_id
    }
  }
}

# ---------- Lambda: Ingest Handler (S3 trigger → Textract → Vector Store) ----------

resource "aws_lambda_function" "ingest_handler" {
  function_name = "is215-ingest-handler"
  role          = data.aws_iam_role.lab_role.arn
  handler       = "ingest_handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 120
  memory_size   = 512

  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)

  environment {
    variables = {
      OPENAI_API_KEY         = var.openai_api_key
      OPENAI_API_BASE        = var.openai_api_base
      OPENAI_VECTOR_STORE_ID = var.openai_vector_store_id
    }
  }
}

resource "aws_lambda_permission" "s3_invoke" {
  statement_id  = "AllowS3Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.ingest_handler.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.knowledge_base.arn
}

resource "aws_s3_bucket_notification" "kb_upload" {
  bucket = aws_s3_bucket.knowledge_base.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.ingest_handler.arn
    events              = ["s3:ObjectCreated:*"]
  }

  depends_on = [aws_lambda_permission.s3_invoke]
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
