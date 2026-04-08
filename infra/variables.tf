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
  description = "Path to knowledge base files uploaded to S3"
  default     = "../knowledge-base/upou-ai-student-support-data"
}

variable "key_name" {
  description = "EC2 key pair name for SSH access (use 'vockey' for Learner Lab)"
  default     = "vockey"
}

variable "openai_api_key" {
  description = "OpenAI API key"
  sensitive   = true
  default     = ""
}

variable "openai_api_base" {
  description = "OpenAI API base URL (custom UPOU proxy)"
  default     = "https://is215-openai.upou.io/v1"
}
