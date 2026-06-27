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

# Sync all knowledge base files to S3 (supports .md, .txt, .pdf, .docx).
resource "null_resource" "sync_knowledge_base" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = "aws s3 sync ${var.knowledge_base_path}/ s3://${aws_s3_bucket.knowledge_base.id}/ --delete"
  }
  depends_on = [aws_s3_bucket.knowledge_base]
}

# ---------- IAM ----------

data "aws_iam_role" "lab_role" {
  name = "LabRole"
}

# ---------- EC2: Frontend ----------

data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-*-x86_64"]
  }
}

resource "aws_security_group" "frontend_sg" {
  name        = "ai-chatbot-frontend-sg"
  description = "Allow HTTP and SSH inbound"

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "frontend" {
  ami                    = data.aws_ami.amazon_linux.id
  instance_type          = "t2.micro"
  key_name               = var.key_name
  vpc_security_group_ids = [aws_security_group.frontend_sg.id]

  user_data = <<-EOF
    #!/bin/bash
    dnf install -y nginx
    systemctl enable nginx
    systemctl start nginx
    mkdir -p /usr/share/nginx/html
    chown -R ec2-user:ec2-user /usr/share/nginx/html
  EOF

  tags = {
    Name = "ai-chatbot-frontend"
  }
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
      S3_BUCKET_NAME             = aws_s3_bucket.knowledge_base.id
      S3_RETRIEVAL_FUNCTION_NAME = aws_lambda_function.chat_handler.function_name
      OPENAI_API_KEY             = var.openai_api_key
      OPENAI_API_BASE            = var.openai_api_base
      OPENAI_MODEL               = var.openai_model
      SYSTEM_PROMPT              = var.system_prompt
    }
  }
}

# ---------- API Gateway ----------

resource "aws_apigatewayv2_api" "chat_api" {
  name          = "ai-chatbot-api"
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
