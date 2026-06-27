variable "aws_region" {
  description = "AWS region"
  default     = "us-east-1"
}

variable "s3_bucket_name" {
  description = "S3 bucket for the knowledge base"
  default     = "ai-assistant-kb"
}

variable "lambda_function_name" {
  description = "Lambda function name"
  default     = "ai-chat-handler"
}

variable "lambda_zip_path" {
  description = "Path to the Lambda deployment zip"
  default     = "../backend/lambda/lambda-deploy.zip"
}

variable "knowledge_base_path" {
  description = "Local path to knowledge base files"
  default     = "../knowledge-base"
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
  description = "OpenAI API base URL"
  default     = "https://api.openai.com/v1"
}

variable "openai_model" {
  description = "OpenAI model to use for routing and answering"
  default     = "gpt-4o-mini"
}

variable "system_prompt" {
  description = "System prompt for the AI assistant"
  default     = "You are a helpful AI assistant. Answer questions using the provided context documents."
}
