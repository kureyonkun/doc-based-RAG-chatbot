#!/bin/bash
set -e

echo "================================"
echo "AI Chatbot — Deploy Pipeline"
echo "================================"

# Check AWS credentials
if [ -z "$AWS_ACCESS_KEY_ID" ]; then
  echo "ERROR: AWS credentials not loaded."
  echo "Update your .env file with fresh Learner Lab creds, then run: direnv allow"
  exit 1
fi

# Check EC2 key path
if [ -z "$EC2_KEY_PATH" ]; then
  echo "ERROR: EC2_KEY_PATH not set in .env"
  echo "Set it to the path of your labsuser.pem file, e.g. EC2_KEY_PATH=~/.ssh/labsuser.pem"
  exit 1
fi

echo "AWS credentials detected."
echo ""

# ---------- Frontend ----------
echo "[1/4] Building frontend..."
cd frontend
npm run build
echo "Frontend built → frontend/dist/"
cd ..

# ---------- Lambda ----------
echo "[2/4] Packaging Lambda..."
cd backend/lambda
rm -rf package lambda-deploy.zip

# Use platform targeting to download AWS Lambda-compatible (Linux) binaries from macOS
python3 -m pip install \
    --platform manylinux2014_x86_64 \
    --target package/ \
    --implementation cp \
    --python-version 3.12 \
    --only-binary=:all: \
    --upgrade \
    -r requirements.txt -q

cd package
zip -r ../lambda-deploy.zip . -q
cd ..
zip lambda-deploy.zip chat_handler.py s3_retrieval.py -q
rm -rf package
echo "Lambda packaged → backend/lambda/lambda-deploy.zip"
cd ../..

# ---------- Terraform ----------
echo "[3/4] Deploying infrastructure..."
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

# ---------- Frontend → EC2 ----------
echo ""
echo "[4/4] Deploying frontend to EC2..."

FRONTEND_IP=$(terraform output -raw frontend_ip)
INSTANCE_ID=$(terraform output -raw frontend_instance_id)
KEY_PATH="${EC2_KEY_PATH/#\~/$HOME}"

chmod 400 "$KEY_PATH"

echo "Waiting for EC2 instance to be ready..."
until ssh -i "$KEY_PATH" -o StrictHostKeyChecking=no -o ConnectTimeout=5 ec2-user@"$FRONTEND_IP" exit 2>/dev/null; do
  echo "  Not ready yet, retrying in 10s..."
  sleep 10
done

echo "Copying frontend files to EC2..."
scp -i "$KEY_PATH" \
  -o StrictHostKeyChecking=no \
  -r ../frontend/dist \
  ec2-user@${FRONTEND_IP}:~/

ssh -i "$KEY_PATH" -o StrictHostKeyChecking=no ec2-user@"$FRONTEND_IP" \
  "sudo cp -r ~/dist/* /usr/share/nginx/html/ && sudo systemctl restart nginx"

echo ""
echo "================================"
echo "Frontend live at: http://${FRONTEND_IP}"
echo "================================"
