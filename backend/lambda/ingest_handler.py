"""
Ingest handler — triggered by S3 when a file is uploaded to the knowledge base bucket.

Flow:
  S3 (PDF/TXT upload) → [Textract if PDF] → OpenAI Files API → OpenAI Vector Store

The extracted text is added to the Vector Store so the chat handler can search
it semantically at query time.
"""

import io
import os

import boto3
from openai import OpenAI


def lambda_handler(event, context):
    vector_store_id = os.environ.get("OPENAI_VECTOR_STORE_ID", "")
    if not vector_store_id:
        print("OPENAI_VECTOR_STORE_ID not set — skipping ingestion.")
        return {"statusCode": 200}

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1"),
    )

    s3       = boto3.client("s3")
    textract = boto3.client("textract")

    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key    = record["s3"]["object"]["key"]
        _process_file(client, s3, textract, bucket, key, vector_store_id)

    return {"statusCode": 200}


# ---------- Helpers ----------

def _process_file(client, s3, textract, bucket, key, vector_store_id):
    print(f"Processing s3://{bucket}/{key}")
    filename = key.split("/")[-1].lower()

    if filename.endswith(".pdf"):
        text        = _extract_pdf(textract, bucket, key)
        upload_name = filename.replace(".pdf", ".txt")
    elif filename.endswith(".txt"):
        obj         = s3.get_object(Bucket=bucket, Key=key)
        text        = obj["Body"].read().decode("utf-8")
        upload_name = filename
    else:
        print(f"Skipping unsupported file type: {filename}")
        return

    # Upload extracted text to OpenAI Files API
    uploaded = client.files.create(
        file=(upload_name, io.BytesIO(text.encode("utf-8")), "text/plain"),
        purpose="assistants",
    )

    # Attach the file to the Vector Store
    client.beta.vector_stores.files.create(
        vector_store_id=vector_store_id,
        file_id=uploaded.id,
    )

    print(f"Ingested {key} → file {uploaded.id} added to vector store {vector_store_id}")


def _extract_pdf(textract, bucket, key):
    """Use AWS Textract to extract all text from a PDF stored in S3."""
    result = textract.detect_document_text(
        Document={"S3Object": {"Bucket": bucket, "Name": key}}
    )
    lines = [
        block["Text"]
        for block in result["Blocks"]
        if block["BlockType"] == "LINE"
    ]
    return "\n".join(lines)
