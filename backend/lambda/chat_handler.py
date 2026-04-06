import json
import os
from dotenv import load_dotenv
load_dotenv()
import openai

#Load all config from environment - nothing hardcoded
openai.api_key  = os.environ.get("OPENAI_API_KEY")
openai.base_url = os.environ.get("OPENAI_BASE_URL")
MODEL           = os.environ.get("OPENAI_MODEL")

#Create System Prompt - Persona
SYSTEM_PROMPT = """
You are an information servicedesk assistant for UP Open University (UPOU). Answer questions strictly based on the provided documentation. If the answer is not found in the documentation, politely inform the user that you dont know and offere to create a support ticket. Do not answer questions unrelated to UPOU."
"""

def call_openai(question, context, history):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
    ]
    response = openai.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=500,
        temperature=0.3
    )
    return response.choices[0].message.content

# Test with static question and no context
answer = call_openai(
    question="What is UPOU?",
    context="",
    history=[]
)

print("Response:", answer)


