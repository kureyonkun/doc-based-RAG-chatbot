#!/bin/bash
set -e

echo "================================"
echo "IS215 — Deploy Pipeline"
echo "================================"

# Check AWS credentials
if [ -z "$AWS_ACCESS_KEY_ID" ]; then
  echo "ERROR: AWS credentials not loaded."
  echo "Update your .env file with fresh Learner Lab creds, then run: direnv allow"
  exit 1
fi

echo "AWS credentials detected."
echo ""

# ---------- Frontend ----------
echo "[1/3] Building frontend..."
cd frontend
npm run build
echo "Frontend built → frontend/dist/"
cd ..

# ---------- Lambda ----------
echo "[2/3] Packaging Lambda..."
cd backend/lambda
rm -rf package lambda-deploy.zip
python3 -m pip install -r requirements.txt -t package/ -q
cd package
zip -r ../lambda-deploy.zip . -q
cd ..
zip lambda-deploy.zip chat_handler.py -q
rm -rf package
echo "Lambda packaged → backend/lambda/lambda-deploy.zip"
cd ../..

# ---------- Terraform ----------
echo "[3/3] Deploying infrastructure..."
cd infra
terraform init -input=false > /dev/null
terraform apply -auto-approve
echo ""
echo "================================"
echo "Deploy complete!"
echo "================================"
terraform output

# Inject the API endpoint into the built frontend config
API_URL=$(terraform output -raw api_endpoint)
echo "window.API_ENDPOINT = '${API_URL}';" > ../frontend/dist/js/config.js
echo "window.API_ENDPOINT = '${API_URL}';" > ../frontend/js/config.js
echo "API endpoint injected into frontend/dist/js/config.js and frontend/js/config.js"
