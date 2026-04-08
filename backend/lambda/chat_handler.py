import json
import os

import boto3
from openai import OpenAI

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

# Maps every S3 key to a short description so OpenAI can pick the right document(s).
DOCUMENTS = {
    "counseling-services/overview/counseling-guidelines-program.md": "Counseling program guidelines and overview",
    "counseling-services/support/counseling-directory.md": "Counseling staff directory and contacts",
    "counseling-services/support/counseling-support-hub.md": "Counseling support hub information",
    "library-services/access/library-access-overview-helpdesk.md": "Library access overview and helpdesk",
    "library-services/access/library-faqs.md": "Library frequently asked questions",
    "library-services/access/library-use-and-access-policy.md": "Library use and access policy",
    "library-services/borrowing/library-borrow-request-portal.md": "Library borrow request portal",
    "library-services/borrowing/library-borrowing-privilege1.md": "Library borrowing privileges part 1",
    "library-services/borrowing/library-borrowing-privilege2.md": "Library borrowing privileges part 2",
    "library-services/borrowing/library-borrowing-privilege3.md": "Library borrowing privileges part 3",
    "library-services/repository/library-apply-authorization-to-deposit-work.md": "How to apply for authorization to deposit work",
    "library-services/repository/library-deposit-work-repository.md": "How to deposit work in the repository",
    "library-services/repository/library-repository-deposit.md": "Repository deposit information",
    "library-services/repository/library-signup-for-repository-account.md": "How to sign up for a repository account",
    "library-services/repository/library-who-is-allowed-deposit-work.md": "Who is allowed to deposit work in the repository",
    "library-services/services/library-document-delivery-service.md": "Library document delivery service",
    "library-services/services/library-find-databases.md": "How to find library databases",
    "library-services/services/library-literature-search-service.md": "Library literature search service",
    "library-services/services/library-referral-service.md": "Library referral service",
    "library-services/turnitin/library-turnitin-draft-coach.md": "Turnitin draft coach service",
    "library-services/turnitin/library-turnitin-similarity-check.md": "Turnitin similarity check service",
    "library-services/visit/library-book-your-visit.md": "How to book a library visit",
    "student-organizations/conduct/student-conduct-discipline.md": "Student conduct and discipline policies",
    "student-organizations/conduct/student-constitution.md": "Student constitution",
    "student-organizations/governance/student-council.md": "Student council information",
    "student-organizations/governance/student-spaces.md": "Student spaces information",
    "student-organizations/resources/student-org-recognition-guide.md": "Student organization recognition guide",
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_document",
            "description": (
                "Retrieve the full content of a UPOU knowledge base document from S3. "
                "Call this before answering to get accurate, up-to-date information. "
                "You may call it multiple times for different documents if needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "description": "The document key to retrieve.",
                        "enum": list(DOCUMENTS.keys()),
                    }
                },
                "required": ["key"],
            },
        },
    }
]


def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
    except (json.JSONDecodeError, TypeError):
        return _response(400, {"error": "Invalid request body."})

    user_message = (body.get("message") or "").strip()
    if not user_message:
        return _response(400, {"error": "message is required."})

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1"),
    )
    s3     = boto3.client("s3")
    bucket = os.environ["S3_BUCKET_NAME"]

    try:
        answer = _chat(client, s3, bucket, user_message)
        return _response(200, {"response": answer})
    except Exception as exc:
        print(f"Error: {exc}")
        return _response(500, {"error": "Something went wrong. Please try again."})


# ---------- Helpers ----------

def _chat(client, s3, bucket, user_message):
    doc_list = "\n".join(f"- {k}: {v}" for k, v in DOCUMENTS.items())

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + f"\n\nAvailable documents:\n{doc_list}",
        },
        {"role": "user", "content": user_message},
    ]

    # First call — let OpenAI decide which document(s) to fetch
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=1024,
        temperature=0.3,
    )

    msg = response.choices[0].message

    # No tool calls — return direct answer
    if not msg.tool_calls:
        return msg.content

    # Execute each tool call (fetch from S3)
    messages.append(msg)

    for tool_call in msg.tool_calls:
        key     = json.loads(tool_call.function.arguments)["key"]
        content = _get_s3_document(s3, bucket, key)
        messages.append({
            "role":         "tool",
            "tool_call_id": tool_call.id,
            "content":      content,
        })

    # Second call — generate final answer with retrieved content
    final = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        max_tokens=1024,
        temperature=0.3,
    )
    return final.choices[0].message.content


def _get_s3_document(s3, bucket, key):
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
        return obj["Body"].read().decode("utf-8")
    except Exception as exc:
        print(f"Failed to fetch s3://{bucket}/{key}: {exc}")
        return f"[Document unavailable: {key}]"


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type":                "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
