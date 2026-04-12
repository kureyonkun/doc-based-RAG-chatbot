import json
import os
import boto3
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

import logging

DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

logger = logging.getLogger()

if os.environ.get("LOCAL_MODE") == "true":
    S3_RETRIEVAL_FUNCTION_NAME = "local"
else:
    S3_RETRIEVAL_FUNCTION_NAME = os.environ["S3_RETRIEVAL_FUNCTION_NAME"]

OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_API_BASE = os.environ["OPENAI_API_BASE"]
OPENAI_MODEL = os.environ["OPENAI_MODEL"]

SYSTEM_PROMPT = (
    "You are an AI helpdesk assistant for UP Open University (UPOU), "
    "specializing in Student Support Services. "
    "Help students, faculty, and staff with questions about admission, enrollment, "
    "academic programs, tuition fees, academic calendar, and university policies. "
    "Use the get_document tool to retrieve relevant information before answering. "
    "If the retrieved documents don't cover the question, say so clearly and advise the user "
    "to contact UPOU directly at helpdesk@upou.edu.ph or visit upou.edu.ph. "
    "Be friendly, clear, and concise."
)

def _invoke_s3_retrieval(query: str) -> dict:

    if os.environ.get("LOCAL_MODE") == "true":
        import s3_retrieval
        event = {"body": json.dumps({"message": query})}
        result = s3_retrieval.lambda_handler(event, {})
        body = json.loads(result.get("body", "{}"))
        context_text = body.get("context", "")
        doc_types = body.get("document_types", [])
        #print(f"[DEBUG] Query: {query}")
        #print(f"[DEBUG] Context length: {len(context_text)}")
        #print(f"[DEBUG] Document types: {doc_types}")
        #print(f"[DEBUG] Context preview: {context_text[:200]}")
        return {"context": context_text, "document_types": doc_types}
    else:
        lambda_client = boto3.client('lambda')
        payload = json.dumps({"body": json.dumps({"message": query})})
        response = lambda_client.invoke(
            FunctionName=S3_RETRIEVAL_FUNCTION_NAME,
            InvocationType='RequestResponse',
            Payload=payload
        )
        result = json.loads(response["Payload"].read())
        body = json.loads(result.get("body", "{}"))
        return {
            "context": body.get("context", ""),
            "document_types": body.get("document_types", [])
        }
    

def _chat(client: OpenAI, user_query: str, context_text: str) -> str: #Send query + context to OpenAI and return the answer.
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": f"{SYSTEM_PROMPT}\n\nContext:\n{context_text}"
            },
            {
                "role": "user",
                "content": user_query
            }
        ]
    )

    return response.choices[0].message.content

def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
        user_message = (body.get("message") or "").strip()
    except (json.JSONDecodeError, TypeError):
        return _response(400, {"error": "Invalid request body."})

    if not user_message:
        return _response(400, {"error": "message is required."})

    try:
        retrieval = _invoke_s3_retrieval(user_message)
        context_text = retrieval["context"]
        doc_types = retrieval["document_types"]

        if not context_text:
            return _response(200, {
                "response": "I'm sorry, I don't have information on that topic.",
                "document_types": []
            })

        client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_API_BASE,
        )
        answer = _chat(client, user_message, context_text)

        return _response(200, {
            "response": answer,
            "document_types": doc_types
        })

    except Exception as exc:
        print(f"Error: {exc}")
        return _response(500, {"error": "Something went wrong. Please try again."})

# ---------- Helpers ----------

def _response(status_code, body): 
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }



