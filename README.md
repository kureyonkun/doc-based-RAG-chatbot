# Doc-Based AI Chatbot

A repository for a document-backed AI chatbot that uses AWS Lambda, API Gateway, S3, and a static frontend.

## Project structure

- `backend/` — Lambda function code, local Flask test server, and Python dependencies.
- `frontend/` — Static frontend assets, build script, and development server.
- `infra/` — Terraform configuration for AWS infrastructure.
- `knowledge-base/` — Document content used by the chatbot (Markdown, text, PDF, DOCX).
- `deploy.sh` — Full deployment pipeline for building frontend, packaging Lambda, deploying infrastructure, and copying the frontend to EC2.

## Features

- Document retrieval from S3
- OpenAI-powered chat responses
- AWS Lambda-backed API
- Static frontend served on EC2 with NGINX
- Terraform-managed AWS resources

## Prerequisites

- Node.js
- Python 3.12
- `pip` for Python package installation
- AWS CLI configured with valid credentials
- Terraform
- `direnv` if using environment file tooling

## Backend setup

1. Install Python dependencies:

```bash
cd backend/lambda
python -m pip install -r requirements.txt
```

2. Run the local Flask test server:

```bash
cd backend/lambda
python local_server.py
```

3. Send a request to the local endpoint:

```bash
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d '{"message": "Hello"}'
```

## Frontend setup

1. Install frontend dependencies if needed.
   The frontend currently uses `build.js` and `server.js` for build/dev.

2. Run the frontend locally:

```bash
cd frontend
node server.js
```

3. Build the frontend:

```bash
cd frontend
npm run build
```

## Deployment

The repository includes a deployment script that builds the frontend, packages the Lambda function, deploys Terraform infrastructure, and uploads the frontend to the EC2 instance.

```bash
./deploy.sh
```

> Ensure AWS credentials are loaded and `EC2_KEY_PATH` is set in your environment before running.

## Terraform

The Terraform configuration in `infra/` creates:

- S3 bucket for the knowledge base
- Lambda function for chat handling
- API Gateway HTTP API
- EC2 instance for serving the frontend

## Knowledge base

Add documents to `knowledge-base/` and they will be synced to the S3 bucket during Terraform deployment.

## Notes

- The Lambda handler reads environment variables such as `OPENAI_API_KEY`, `OPENAI_API_BASE`, and `OPENAI_MODEL`.
- Local mode is supported via `LOCAL_MODE=true` in the backend to use direct retrieval from `s3_retrieval.py`.

## License

This project is licensed under the terms in `LICENSE`.
