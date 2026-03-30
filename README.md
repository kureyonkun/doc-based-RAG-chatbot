# IS 215 — UPOU AI Helpdesk Assistant

A context-aware RAG chatbot that assists stakeholders with inquiries about UP Open University (UPOU), specializing in **Student Support Services**.

## Architecture

```
User ──► EC2 (Nginx + React) ──► API Gateway ──► Lambda (Python)
                                                    ├── S3 (Knowledge Base)
                                                    ├── OpenAI API
                                                    ├── DynamoDB (Tickets)
                                                    └── SES (Email Alerts)
```

## Tech Stack

| Layer     | Technology                |
| --------- | ------------------------- |
| Frontend  | React + TypeScript (Vite) |
| Backend   | AWS Lambda (Python 3.12)  |
| AI Engine | OpenAI GPT API            |
| Storage   | Amazon S3                 |
| Infra     | Terraform                 |
| Hosting   | Amazon EC2 + Nginx        |

---

## Prerequisites

### 1. Windows Tools

Install the following on your Windows machine:

- [Node.js](https://nodejs.org) (v18+)
- [Python](https://www.python.org/downloads) (3.12+)
- [Git](https://git-scm.com)
- [WSL](https://learn.microsoft.com/en-us/windows/wsl/install) (Ubuntu)

Verify installations (restart PowerShell after installing):

```powershell
node -v
npm -v
python --version
git --version
wsl --version
```

### 2. WSL Setup

Open PowerShell and enter WSL:

```powershell
wsl
```

Install required tools inside WSL:

```bash
# direnv (auto-loads environment variables)
sudo apt update && sudo apt install -y direnv zip

# Add direnv hook to bash
echo 'eval "$(direnv hook bash)"' >> ~/.bashrc
source ~/.bashrc

# Terraform
sudo apt install -y gnupg software-properties-common
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform

# Verify
direnv --version
terraform -version
```

### 3. Git Config

```bash
git config --global user.name "Your Name"
git config --global user.email "your-email@up.edu.ph"
```

---

## Project Setup

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/is215-chatbot.git
cd is215-chatbot
```

### 2. AWS Credentials (direnv)

This project uses `direnv` to auto-load AWS credentials from a `.env` file. The `.envrc` file (committed to Git) tells direnv to read from `.env`. The `.env` file (gitignored) holds your actual secrets.

**Get your credentials:**

1. Go to [AWS Academy Learner Lab](https://awsacademy.instructure.com)
2. Click **Start Lab** → wait for green indicator
3. Click **AWS Details** (top right) → **Show** next to **AWS CLI**
4. Copy the three values

**Create your `.env` file:**

```bash
nano .env
```

Paste the following with your actual values:

```
AWS_ACCESS_KEY_ID=ASIAxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxx
AWS_SESSION_TOKEN=xxxxxxxxxxxxxxxx...
AWS_REGION=us-east-1
```

Save (`Ctrl+O` → `Enter` → `Ctrl+X`), then allow direnv:

```bash
direnv allow
```

Verify:

```bash
echo $AWS_ACCESS_KEY_ID
```

> **Note:** Learner Lab credentials expire every ~4 hours. Update `.env` with fresh creds each session — direnv picks them up automatically.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
```

App runs at `http://localhost:5173`.

### Build for Production

```bash
npm run build
```

Output goes to `frontend/dist/`.

---

## Backend (Lambda)

The Lambda function code lives in `backend/lambda/`. To create the deployment package:

```bash
cd backend/lambda
python -m venv .venv
source .venv/bin/activate        # WSL/Linux
# .venv\Scripts\Activate.ps1     # Windows PowerShell
pip install -r requirements.txt
```

### Package for Lambda

```bash
cd backend/lambda
pip install -r requirements.txt -t package/
cd package && zip -r ../lambda-deploy.zip . && cd ..
zip lambda-deploy.zip chat_handler.py
```

---

## Infrastructure (Terraform)

Terraform manages the S3 bucket, Lambda function, and API Gateway.

### First-Time Setup

```bash
cd infra

# Create your tfvars with your OpenAI key
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
# Fill in: openai_api_key = "sk-..."

# Initialize and deploy
terraform init
terraform plan       # dry run — review changes
terraform apply      # deploy — type 'yes' to confirm
```

After apply, Terraform outputs:

- `api_endpoint` — use this as `VITE_API_ENDPOINT` in the frontend
- `s3_bucket` — your knowledge base bucket name
- `lambda_function` — your Lambda function name

### Update Infrastructure

After making changes to `.tf` files:

```bash
terraform plan       # preview changes
terraform apply      # apply changes
```

### Tear Down (if needed)

```bash
terraform destroy
```

---

## Deployment

The `deploy.sh` script automates the full build and deploy pipeline. From WSL in the project root:

```bash
chmod +x deploy.sh
./deploy.sh
```

This runs three steps in order: builds the frontend, packages the Lambda zip, and runs `terraform apply`. Make sure your `.env` has fresh Learner Lab credentials before running.

---

## Project Structure

```
is215-chatbot/
├── frontend/                # React + TypeScript (Vite)
│   ├── src/
│   └── package.json
├── backend/
│   └── lambda/              # Lambda function code (Python)
│       ├── chat_handler.py
│       └── requirements.txt
├── infra/                   # Terraform configs
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── knowledge-base/
│   └── processed/           # Cleaned docs uploaded to S3
├── .env.example             # Template for AWS credentials
├── .envrc                   # direnv config (just says "dotenv")
├── .gitattributes           # Enforces LF line endings for scripts
├── .gitignore
├── deploy.sh                # One-command build & deploy
└── README.md
```

---

## Environment Files

| File                 | Committed | Purpose                            |
| -------------------- | --------- | ---------------------------------- |
| `.envrc`             | Yes       | Tells direnv to load `.env`        |
| `.env.example`       | Yes       | Template for teammates             |
| `.env`               | **No**    | Actual AWS credentials (gitignored)|
| `.gitattributes`     | Yes       | Enforces LF line endings for scripts |
| `deploy.sh`          | Yes       | One-command build & deploy pipeline |
| `terraform.tfvars.example` | Yes | Template for Terraform secrets     |
| `terraform.tfvars`   | **No**    | Actual OpenAI key (gitignored)     |

---

## .gitignore

```
# Environment files
.env
.env.*

# Node
node_modules/

# Python
__pycache__/
*.pyc

# Logs
*.log

# OS
.DS_Store
Thumbs.db

# Terraform
infra/.terraform/
infra/*.tfstate*
infra/terraform.tfvars

# Lambda build artifacts
**/package/
backend/lambda/lambda-deploy.zip
```

---

## Team

- **Category:** Student Support Services
- **Members:**
  - Marck Ivan Camama
  - Ryan Co
  - Arnel Tristan Cruz
  - Arnold Manlangit
  - Ervin Joshua Navarro
  - Kimverly Tumambing
  - Maria Preciosa Apaya
  - Mark Anthony Morada
  - Sannie Agnes Genito