import json
import os
import boto3
from openai import OpenAI

DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

S3_BUCKET = os.environ['S3_BUCKET_NAME']

LOCAL_MODE = os.environ.get("LOCAL_MODE", "false").lower() == "true"
LOCAL_KB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'knowledge-base')

# Populated once per cold start; reused on warm invocations.
_TOOLS_CACHE = None
_DIRMAP_CACHE = None


# ── Text extraction ──────────────────────────────────────────────────────────

def extract_text(content: bytes, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext in ('.md', '.txt'):
        return content.decode('utf-8', errors='replace')
    elif ext == '.pdf':
        import pdfplumber
        import io
        max_pages = int(os.environ.get('MAX_PDF_PAGES', '20'))
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            parts = [p.extract_text() for p in pdf.pages[:max_pages] if p.extract_text()]
        return '\n\n'.join(parts)
    elif ext == '.docx':
        import docx
        import io
        doc = docx.Document(io.BytesIO(content))
        return '\n'.join(p.text for p in doc.paragraphs if p.text.strip())
    else:
        print(f"[WARN] Unsupported file type skipped: {filename}")
        return ''


# ── Category discovery ───────────────────────────────────────────────────────

def _make_tool(folder_name: str) -> dict:
    fn_name = 'get_' + folder_name.replace('-', '_')
    readable = folder_name.replace('-', ' ').title()
    return {
        "type": "function",
        "function": {
            "name": fn_name,
            "description": f"Retrieve documents from the {readable} knowledge base section.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The user's question"}
                },
                "required": ["query"]
            }
        }
    }


def discover_categories(s3_client, bucket: str):
    paginator = s3_client.get_paginator('list_objects_v2')
    prefixes = set()
    for page in paginator.paginate(Bucket=bucket, Delimiter='/'):
        for cp in page.get('CommonPrefixes', []):
            prefixes.add(cp['Prefix'])

    tools, dirmap = [], {}
    for prefix in sorted(prefixes):
        folder_name = prefix.rstrip('/')
        fn_name = 'get_' + folder_name.replace('-', '_')
        tools.append(_make_tool(folder_name))
        dirmap[fn_name] = prefix
    return tools, dirmap


def discover_local_categories(kb_path: str):
    tools, dirmap = [], {}
    if not os.path.isdir(kb_path):
        return tools, dirmap
    for entry in sorted(os.listdir(kb_path)):
        if os.path.isdir(os.path.join(kb_path, entry)):
            fn_name = 'get_' + entry.replace('-', '_')
            tools.append(_make_tool(entry))
            dirmap[fn_name] = entry + '/'
    return tools, dirmap


# ── S3 / local file helpers ──────────────────────────────────────────────────

def list_s3_objects_in_folder(path_to_folder: str):
    s3 = boto3.resource('s3')
    bucket = s3.Bucket(S3_BUCKET)
    return [obj.key for obj in bucket.objects.filter(Prefix=path_to_folder)]


def concatenate_files(file_path_list: list) -> dict:
    s3 = boto3.client('s3')
    combined_content = ''
    doc_types = []

    for key in file_path_list:
        filename = key.split('/')[-1]
        if not filename:
            continue
        try:
            response = s3.get_object(Bucket=S3_BUCKET, Key=key)
            raw = response['Body'].read()
        except Exception as exc:
            print(f"[WARN] Could not fetch s3://{S3_BUCKET}/{key}: {exc}")
            continue

        text = extract_text(raw, filename)
        if not text:
            continue

        combined_content += '\n\n' + text
        for line in text.splitlines():
            if line.lower().startswith('document type:'):
                doc_type = line.split(':', 1)[1].strip()
                if doc_type not in doc_types:
                    doc_types.append(doc_type)
                break

    return {'context': combined_content, 'document_types': doc_types}


def read_local_folder(relative_path: str) -> dict:
    folder = os.path.join(LOCAL_KB_PATH, relative_path.rstrip('/').replace('/', os.sep))
    combined = ''
    doc_types = []
    if not os.path.exists(folder):
        return {'context': '', 'document_types': []}
    for filename in sorted(os.listdir(folder)):
        filepath = os.path.join(folder, filename)
        if not os.path.isfile(filepath):
            continue
        with open(filepath, 'rb') as f:
            raw = f.read()
        text = extract_text(raw, filename)
        if not text:
            continue
        combined += '\n\n' + text
        for line in text.splitlines():
            if line.lower().startswith('document type:'):
                doc_type = line.split(':', 1)[1].strip()
                if doc_type not in doc_types:
                    doc_types.append(doc_type)
                break
    return {'context': combined, 'document_types': doc_types}


def default_func(s3path: str) -> dict:
    print(f"[DEBUG] Fetching path: {s3path}")
    if LOCAL_MODE:
        return read_local_folder(s3path)
    else:
        file_list = list_s3_objects_in_folder(s3path)
        return concatenate_files(file_list)


# ── Routing ──────────────────────────────────────────────────────────────────

def route_question(question: str) -> dict:
    global _TOOLS_CACHE, _DIRMAP_CACHE

    if _TOOLS_CACHE is None:
        if LOCAL_MODE:
            _TOOLS_CACHE, _DIRMAP_CACHE = discover_local_categories(LOCAL_KB_PATH)
        else:
            s3_client = boto3.client('s3')
            _TOOLS_CACHE, _DIRMAP_CACHE = discover_categories(s3_client, S3_BUCKET)

    if not _TOOLS_CACHE:
        print("[WARN] No categories discovered — knowledge base may be empty.")
        return {'context': '', 'document_types': []}

    client = OpenAI(
        api_key=os.environ['OPENAI_API_KEY'],
        base_url=os.environ['OPENAI_API_BASE'],
    )
    model = os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": question}],
        tools=_TOOLS_CACHE,
        tool_choice="auto"
    )

    tool_calls = response.choices[0].message.tool_calls
    print(f"[DEBUG] Tool calls: {tool_calls}")

    if not tool_calls:
        print("[DEBUG] No directory matched.")
        return {'context': '', 'document_types': []}

    combined_context = ''
    all_doc_types = []

    for tc in tool_calls:
        fn = tc.function.name
        s3_path = _DIRMAP_CACHE.get(fn)
        if s3_path is None:
            print(f"[WARN] Tool call {fn} not in directory map — skipping.")
            continue
        result = default_func(s3_path)
        if result:
            combined_context += result['context']
            for dt in result['document_types']:
                if dt not in all_doc_types:
                    all_doc_types.append(dt)

    return {'context': combined_context, 'document_types': all_doc_types}


# ── Lambda entry point ───────────────────────────────────────────────────────

def lambda_handler(event, context):
    try:
        body = json.loads(event.get('body') or '{}')
        user_message = body.get('message', '').strip()

        if not user_message:
            return _response(400, {'error': 'message is required.'})

        result = route_question(user_message)

        return _response(200, {
            'context': result['context'],
            'document_types': result['document_types']
        })

    except Exception as exc:
        print(f"Error: {exc}")
        return _response(500, {'error': 'Something went wrong.'})


def _response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
        },
        'body': json.dumps(body),
    }
