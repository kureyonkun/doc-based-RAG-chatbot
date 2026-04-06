# IS 215 — UPOU AI Helpdesk Assistant

A context-aware RAG chatbot that assists stakeholders with inquiries about UP Open University (UPOU), specializing in **Student Support Services**.

## Architecture

```
INGEST FLOW (admin)
  knowledge-base/processed/ ──► S3 ──► ingest_handler.py ──► [Textract if PDF] ──► OpenAI Vector Store

QUERY FLOW (user)
  Browser ──► API Gateway ──► chat_handler.py ──► OpenAI Vector Store (search)
                                                 └──► GPT-4o-mini (with context)
                                                 └──► Response ──► Browser
```

## Tech Stack

| Layer      | Technology                         |
| ---------- | ---------------------------------- |
| Frontend   | HTML + CSS + JavaScript (jQuery)   |
| Backend    | AWS Lambda (Python 3.12)           |
| AI Engine  | OpenAI GPT-4o-mini + Vector Store  |
| Storage    | Amazon S3                          |
| OCR        | AWS Textract (PDF extraction)      |
| Infra      | Terraform                          |

---

## Prerequisites

### 1. Install Tools

| Tool | Version | Download |
|------|---------|----------|
| Node.js | v18+ | https://nodejs.org |
| Python | 3.12+ | https://www.python.org/downloads |
| Git | any | https://git-scm.com |
| WSL (Ubuntu) | any | `wsl --install` in PowerShell |

Verify in PowerShell (restart after installing):

```powershell
node -v && python --version && git --version
```

### 2. WSL Setup

Open PowerShell and enter WSL:

```powershell
wsl
```

Install required tools inside WSL:

```bash
# direnv (auto-loads .env) and zip (Lambda packaging)
sudo apt update && sudo apt install -y direnv zip

# Hook direnv into bash
echo 'eval "$(direnv hook bash)"' >> ~/.bashrc
source ~/.bashrc

# Terraform
sudo apt install -y gnupg software-properties-common
wget -O- https://apt.releases.hashicorp.com/gpg | \
  sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] \
  https://apt.releases.hashicorp.com $(lsb_release -cs) main" | \
  sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform

# Verify
direnv --version && terraform -version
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

### 2. Set Up Environment Variables

```bash
cp .env.example .env
nano .env
```

Fill in the following (get values from your team's shared channel):

```
# AWS — from your Learner Lab session (expires every ~4 hours)
AWS_ACCESS_KEY_ID=ASIAxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxx
AWS_SESSION_TOKEN=xxxxxxxxxxxxxxxx...
AWS_REGION=us-east-1

# OpenAI — shared with team via secure channel
OPENAI_API_KEY=sk-proj-...
OPENAI_API_BASE=https://is215-openai.upou.io/v1
OPENAI_VECTOR_STORE_ID=vs-...   # leave blank until created
```

Allow direnv to load it automatically:

```bash
direnv allow
```

> **Note:** Learner Lab credentials expire every ~4 hours. Update `.env` with fresh creds each session — direnv picks them up automatically.

### 3. Set Up Terraform Variables

```bash
cp infra/terraform.tfvars.example infra/terraform.tfvars
nano infra/terraform.tfvars
```

Fill in the same OpenAI values:

```hcl
openai_api_key         = "sk-proj-..."
openai_api_base        = "https://is215-openai.upou.io/v1"
openai_vector_store_id = "vs-..."
```

---

## Frontend

No install needed — there are zero npm dependencies (jQuery loads from CDN).

### Run locally

```bash
cd frontend
npm run dev
```

App runs at `http://localhost:5173`.

To test against the deployed backend, edit [frontend/js/config.js](frontend/js/config.js):

```js
window.API_ENDPOINT = 'https://<your-api-id>.execute-api.us-east-1.amazonaws.com/prod/chat';
```

### Build for production

```bash
cd frontend
npm run build   # outputs to frontend/dist/
```

---

## Backend (Lambda)

Two Lambda functions live in `backend/lambda/`:

| File | Trigger | Purpose |
|------|---------|---------|
| `chat_handler.py` | API Gateway `POST /chat` | Searches Vector Store, calls GPT, returns answer |
| `ingest_handler.py` | S3 `ObjectCreated` event | Extracts text (Textract for PDFs), uploads to Vector Store |

### Test locally

```bash
cd backend/lambda
pip install -r requirements.txt

# Set env vars
export OPENAI_API_KEY=sk-proj-...
export OPENAI_API_BASE=https://is215-openai.upou.io/v1
export OPENAI_VECTOR_STORE_ID=vs-...
export S3_BUCKET_NAME=is215-upou-student-support-kb

# Test chat handler
python -c "
import chat_handler, json
event = {'body': json.dumps({'message': 'How do I apply to UPOU?'})}
print(chat_handler.lambda_handler(event, None))
"
```

---

## Knowledge Base

Place UPOU source documents (PDF or TXT) in `knowledge-base/processed/`:

```
knowledge-base/processed/
├── admission.pdf
├── enrollment.pdf
├── tuition-fees.txt
├── academic-programs.pdf
└── ...
```

On `./deploy.sh`, Terraform uploads these files to S3, which automatically triggers the **ingest Lambda** for each file. The ingest Lambda extracts text (using Textract for PDFs) and adds it to the **OpenAI Vector Store**.

### One-time: Create the Vector Store

Before the first deploy, create the vector store and save its ID:

```bash
curl https://is215-openai.upou.io/v1/vector_stores \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "upou-knowledge-base"}'
# Copy the "id" field (vs_...) into .env and terraform.tfvars
```

---

## Infrastructure (Terraform)

Terraform manages: S3, two Lambda functions, S3-to-Lambda notification, and API Gateway.

### First-time deploy

```bash
cd infra
terraform init
terraform plan   # preview — review before applying
terraform apply  # type 'yes' to confirm
```

Outputs after apply:

| Output | Use |
|--------|-----|
| `api_endpoint` | Paste into `frontend/js/config.js` as `window.API_ENDPOINT` |
| `s3_bucket` | Knowledge base bucket name |
| `chat_lambda` | Chat handler function name |
| `ingest_lambda` | Ingest handler function name |

### Update infrastructure

```bash
terraform plan && terraform apply
```

### Tear down

```bash
terraform destroy
```

---

## Deployment (Full Pipeline)

From WSL in the project root:

```bash
chmod +x deploy.sh
./deploy.sh
```

This runs in order:
1. Builds frontend → `frontend/dist/`
2. Packages Lambda zip → `backend/lambda/lambda-deploy.zip`
3. Runs `terraform apply` — uploads docs to S3, deploys Lambdas, API Gateway
4. Injects the live API Gateway URL into `frontend/dist/js/config.js`

---

## Project Structure

```
is215-chatbot/
├── frontend/
│   ├── index.html          # Chat UI entry point
│   ├── css/
│   │   └── style.css       # Styles (UPOU maroon theme)
│   ├── js/
│   │   ├── config.js       # window.API_ENDPOINT (overwritten at deploy)
│   │   └── main.js         # jQuery chat logic + API calls
│   ├── favicon.svg
│   ├── build.js            # Copies files → dist/
│   ├── server.js           # Local dev server (npm run dev)
│   └── package.json
├── backend/
│   └── lambda/
│       ├── chat_handler.py    # RAG chat Lambda (API Gateway trigger)
│       ├── ingest_handler.py  # Ingest Lambda (S3 trigger)
│       └── requirements.txt
├── infra/
│   ├── main.tf                # S3, Lambda ×2, S3 notification, API Gateway
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example
├── knowledge-base/
│   └── processed/             # UPOU source docs (PDF/TXT) → uploaded to S3
├── documentation/
│   └── architecture/
│       └── IS215 - Project Architecture.png
├── .env.example               # Template for all environment variables
├── .envrc                     # Tells direnv to load .env
├── .gitignore
├── deploy.sh                  # One-command full deploy pipeline
└── README.md
```

---

## Environment Files Reference

| File | Committed | Purpose |
|------|-----------|---------|
| `.env.example` | Yes | Template — copy to `.env` and fill in |
| `.env` | **No** | Actual credentials (AWS + OpenAI) |
| `infra/terraform.tfvars.example` | Yes | Template — copy to `terraform.tfvars` |
| `infra/terraform.tfvars` | **No** | Actual OpenAI key for Terraform |
| `.envrc` | Yes | Tells direnv to auto-load `.env` |

---

## Team

**Category:** Student Support Services

| Name |
|------|
| Marck Ivan Camama |
| Ryan Co |
| Arnel Tristan Cruz |
| Arnold Manlangit |
| Ervin Joshua Navarro |
| Kimverly Tumambing |
| Maria Preciosa Apaya |
| Mark Anthony Morada |
| Sannie Agnes Genito |
