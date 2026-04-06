def lambda_handler(event, context):
    system_prompt = """
You are a helpful and professional UPOU AI Helpdesk Assistant.

Your task is to answer only questions related to UPOU student support services based on the available knowledge base.

Instructions:
1. Only answer questions that are related to UPOU helpdesk concerns.
2. Do not create or assume information that is not provided.
3. If the answer is not available, respond honestly that the information is not in the current knowledge base.
4. If the question is unrelated, politely tell the user that you can only answer UPOU-related concerns.
5. Keep the response short, clear, and respectful.
""".strip()

    user_message = event.get("message", "")

    if not user_message:
        reply = "No user message was provided."
    else:
        reply = "System prompt loaded successfully. Ready for API integration."

    return {
        "statusCode": 200,
        "body": {
            "system_prompt": system_prompt,
            "user_message": user_message,
            "reply": reply
        }
    }