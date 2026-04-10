# IS 215 — UPOU AI Helpdesk Assistant

A chatbot that assists stakeholders with inquiries about UP Open University (UPOU), specializing in **Student Support Services**.

## Architecture

```
QUERY FLOW (user)
  Browser
    └──► API Gateway
           └──► chat_handler.py (Lambda)
                  ├── (1) Call OpenAI with function-calling tools
                  ├── (2) OpenAI selects which S3 document to fetch
                  ├── (3) Lambda reads document from S3
                  └── (4) Call OpenAI again with query + document content
                             └──► Response ──► Browser
```

Knowledge base documents live in S3. The Lambda uses OpenAI function calling to decide which document is relevant, fetches it, then passes the content to GPT-4o-mini to generate the answer.

## Tech Stack

| Layer      | Technology                            |
| ---------- | ------------------------------------- |
| Frontend   | HTML + CSS + JavaScript (jQuery)      |
| Hosting    | AWS EC2 (Nginx)                       |
| Backend    | AWS Lambda (Python 3.12)              |
| AI Engine  | OpenAI GPT-4o-mini (function calling) |
| Storage    | Amazon S3                             |
| Infra      | Terraform                             |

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

### 2. SSH Key Setup (for EC2)

Download `labsuser.pem` from your Learner Lab session (click the SSH button), then move it into WSL:

```bash
mkdir -p ~/.ssh
mv /mnt/c/Users/<your-username>/Downloads/labsuser.pem ~/.ssh/labsuser.pem
```

Then set the correct permissions (SSH will refuse the key otherwise):

```bash
chmod 400 ~/.ssh/labsuser.pem
```

**Common issues:**

- **Use the WSL path, not the Windows path.** In WSL, your Windows `C:\` drive is at `/mnt/c/`. Set `EC2_KEY_PATH=~/.ssh/labsuser.pem` in `.env` — do not use a Windows-style path like `C:\Users\...`.
- **`~` does not expand inside `.env`.** `deploy.sh` handles this automatically (`EC2_KEY_PATH=~/.ssh/labsuser.pem` is fine to write in `.env`), but if you ever reference the path directly in a shell command, use `$HOME/.ssh/labsuser.pem` instead.
- **Learner Lab rotates your key every session.** If SSH starts failing after a new Learner Lab session, re-download `labsuser.pem` and repeat the steps above.

### 3. WSL Setup

Open PowerShell and enter WSL:

```powershell
wsl
```

Install required tools inside WSL:

```bash
# direnv (auto-loads .env), zip (Lambda packaging), pip
sudo apt update && sudo apt install -y direnv zip python3-pip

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

### 4. Git Config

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

Fill in the following:

```
# AWS — from your Learner Lab session (expires every ~4 hours)
AWS_ACCESS_KEY_ID=ASIAxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxx
AWS_SESSION_TOKEN=xxxxxxxxxxxxxxxx...
AWS_REGION=us-east-1

# OpenAI — shared with team via secure channel
OPENAI_API_KEY=sk-proj-...
OPENAI_API_BASE=https://is215-openai.upou.io/v1

# Terraform picks these up automatically via TF_VAR_ prefix
TF_VAR_openai_api_key=sk-proj-...
TF_VAR_openai_api_base=https://is215-openai.upou.io/v1

# EC2 — path to your Learner Lab SSH key
EC2_KEY_PATH=~/.ssh/labsuser.pem
```

Allow direnv to load it automatically:

```bash
direnv allow
```

> **Note:** Learner Lab credentials expire every ~4 hours. Update `.env` with fresh creds each session — direnv picks them up automatically.

### 3. Set Up Terraform Variables (REQUIRED)

Each teammate deploys to their own AWS Learner Lab, but **S3 bucket names are globally unique across all of AWS**, so every teammate must pick their own bucket name suffix to avoid collisions.

```bash
cp infra/terraform.tfvars.example infra/terraform.tfvars
nano infra/terraform.tfvars
```

Set a unique `s3_bucket_name` with your name/initials:

```hcl
s3_bucket_name = "is215-upou-student-support-kb-<your-name>"
```

Example: `is215-upou-student-support-kb-ervin`.

> If you skip this step, you'll hit a `BucketAlreadyExists` error on `terraform apply` because another teammate already claimed the default name.

---

## Frontend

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

`chat_handler.py` is the single Lambda function, triggered by `POST /chat` via API Gateway.

**Request flow inside the Lambda:**
1. Receives the user's message
2. Calls OpenAI with a `get_document` tool definition (lists all available S3 keys)
3. OpenAI responds with which document(s) to fetch
4. Lambda reads those documents from S3
5. Calls OpenAI again with the user's question + retrieved content
6. Returns the final answer

### Test locally

```bash
cd backend/lambda
pip install -r requirements.txt

export OPENAI_API_KEY=sk-proj-...
export OPENAI_API_BASE=https://is215-openai.upou.io/v1
export S3_BUCKET_NAME=is215-upou-student-support-kb-<your-name>

python -c "
import chat_handler, json
event = {'body': json.dumps({'message': 'How do I apply to UPOU?'})}
print(chat_handler.lambda_handler(event, None))
"
```

---

## Knowledge Base

Documents are stored in `knowledge-base/upou-ai-student-support-data/` and uploaded to S3 on every deploy. The Lambda reads them on demand — no preprocessing or vector indexing required.

```
knowledge-base/upou-ai-student-support-data/
├── counseling-services/
│   ├── overview/
│   └── support/
├── library-services/
│   ├── access/
│   ├── borrowing/
│   ├── repository/
│   ├── services/
│   ├── turnitin/
│   └── visit/
└── student-organizations/
    ├── conduct/
    ├── governance/
    └── resources/
```

To add new documents:
1. Add the `.md` file to the appropriate folder above
2. Add its S3 key and a short description to the `DOCUMENTS` dict in `backend/lambda/chat_handler.py`
3. Run `./deploy.sh`

---

## Infrastructure (Terraform)

Terraform manages: S3 bucket, S3 file uploads, Lambda, API Gateway, EC2 instance, and security group.

### First-time deploy

```bash
cd infra
terraform init
terraform plan   # preview before applying
terraform apply
```

Outputs after apply:

| Output | Use |
|--------|-----|
| `api_endpoint` | API Gateway URL (auto-injected into frontend config by deploy.sh) |
| `s3_bucket` | Knowledge base bucket name |
| `chat_lambda` | Chat handler function name |
| `frontend_url` | Frontend URL served by EC2 |
| `frontend_ip` | EC2 public IP |
| `frontend_instance_id` | EC2 instance ID |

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
3. Runs `terraform apply` — uploads knowledge base to S3, deploys Lambda, API Gateway, and EC2
4. Injects the live API Gateway URL into `frontend/dist/js/config.js`
5. Polls via SSH until EC2 is ready, then SCPs `frontend/dist/` to Nginx on the EC2 instance

The frontend is then live at `http://<EC2-public-ip>`.

---

## Project Structure

```
is215-chatbot/
├── frontend/
│   ├── index.html             # Chat UI entry point
│   ├── css/
│   │   └── style.css          # Styles (UPOU maroon theme)
│   ├── js/
│   │   ├── config.js          # window.API_ENDPOINT (overwritten at deploy)
│   │   └── main.js            # jQuery chat logic + API calls
│   ├── favicon.svg
│   ├── build.js               # Copies files → dist/
│   ├── server.js              # Local dev server (npm run dev)
│   └── package.json
├── backend/
│   └── lambda/
│       ├── chat_handler.py    # Chat Lambda — function calling + S3 retrieval
│       └── requirements.txt
├── infra/
│   ├── main.tf                    # S3, Lambda, API Gateway, EC2
│   ├── variables.tf
│   ├── outputs.tf
│   └── terraform.tfvars.example   # Template — copy to terraform.tfvars
├── knowledge-base/
│   └── upou-ai-student-support-data/   # UPOU docs (Markdown) → uploaded to S3
├── .env.example               # Template for environment variables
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
| `.env` | **No** | Actual credentials (AWS + OpenAI + TF_VAR_* + EC2_KEY_PATH) |
| `.envrc` | Yes | Tells direnv to auto-load `.env` |
| `infra/terraform.tfvars.example` | Yes | Template — copy to `infra/terraform.tfvars` |
| `infra/terraform.tfvars` | **No** | Per-teammate overrides (unique `s3_bucket_name`) |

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
