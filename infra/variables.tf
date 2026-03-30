variable "aws_region" {
  description = "AWS region"
  default     = "us-east-1"
}

variable "s3_bucket_name" {
  description = "S3 bucket for UPOU knowledge base"
  default     = "is215-upou-student-support-kb"
}

variable "lambda_function_name" {
  description = "Lambda function name"
  default     = "is215-chat-handler"
}

variable "lambda_zip_path" {
  description = "Path to the Lambda deployment zip"
  default     = "../backend/lambda/lambda-deploy.zip"
}

variable "knowledge_base_path" {
  description = "Path to processed knowledge base files"
  default     = "../knowledge-base/processed"
}

variable "openai_api_key" {
  description = "OpenAI API key"
  sensitive   = true
  default     = ""
}
