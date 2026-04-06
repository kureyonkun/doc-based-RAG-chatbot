import json
import os

from openai import OpenAI

SYSTEM_PROMPT = (
    "You are an AI helpdesk assistant for UP Open University (UPOU), "
    "specializing in Student Support Services. "
    "Help students, faculty, and staff with questions about admission, enrollment, "
    "academic programs, tuition fees, academic calendar, and university policies. "
    "Base your answers strictly on the provided context from official UPOU documents. "
    "If the context does not cover the question, say so clearly and advise the user "
    "to contact UPOU directly at helpdesk@upou.edu.ph or visit upou.edu.ph. "
    "Be friendly, clear, and concise."
)


def lambda_handler(event, context):
    # Parse request body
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
    vector_store_id = os.environ.get("OPENAI_VECTOR_STORE_ID", "")

    try:
        context_text = _retrieve_context(client, vector_store_id, user_message)
        answer       = _chat(client, user_message, context_text)
        return _response(200, {"response": answer})
    except Exception as exc:
        print(f"Error: {exc}")
        return _response(500, {"error": "Something went wrong. Please try again."})



# ---------- Helpers ----------

def _retrieve_context(client, vector_store_id, query):
    """Search the OpenAI Vector Store and return relevant text chunks.
    Returns an empty string if OPENAI_VECTOR_STORE_ID is not yet configured."""
    if not vector_store_id:
        print("OPENAI_VECTOR_STORE_ID not set — skipping vector store search.")
        return ""

    results = client.beta.vector_stores.search(
        vector_store_id=vector_store_id,
        query=query,
        max_num_results=5,
    )

    chunks = []
    for item in results.data:
        for block in item.content:
            if hasattr(block, "text"):
                chunks.append(block.text)

    return "\n\n".join(chunks)


def _chat(client, user_message, context_text):
    """Send user message + retrieved context to the LLM."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if context_text:
        messages.append({
            "role": "system",
            "content": f"Relevant UPOU documentation:\n\n{context_text}",
        })

    messages.append({"role": "user", "content": user_message})

    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        max_tokens=1024,
        temperature=0.3,
    )
    return completion.choices[0].message.content


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
