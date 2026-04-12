import json
import os
import boto3
from openai import OpenAI

DEBUG = os.environ.get("DEBUG", "false").lower() == "true"


S3_BUCKET = os.environ['S3_BUCKET_NAME']


# ----LOCAL HELPERS ------------------------------------

LOCAL_MODE = os.environ.get("LOCAL_MODE", "false").lower() == "true"
LOCAL_KB_PATH = os.path.join(
    os.path.dirname(__file__), '..', '..', 
    'knowledge-base', 'upou-ai-student-support-data'
)

def read_local_folder(relative_path: str) -> dict:
    folder = os.path.join(LOCAL_KB_PATH, relative_path.replace('/', os.sep))
    combined = ''
    doc_types = []
    if not os.path.exists(folder):
        #print(f"[LOCAL] Folder not found: {folder}")
        return {'context': '', 'document_types': []}
    for filename in os.listdir(folder):
        filepath = os.path.join(folder, filename)
        if os.path.isfile(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                combined += "\n\n" + content
                for line in content.splitlines():
                    if line.lower().startswith('document type:'):
                        doc_type = line.split(':', 1)[1].strip()
                        if doc_type not in doc_types:
                            doc_types.append(doc_type)
                        break
    return {'context': combined, 'document_types': doc_types}

# ── S3 helpers (For AWS deployment) ─────────────────────────────────────

def list_s3_objects():
    
    s3 = boto3.client('s3')
    response = s3.list_objects_v2(
        Bucket=S3_BUCKET
    )
    # for obj in response.get('Contents', []):
    #     print(obj['Key'])
    return response

def list_s3_objects_in_folder(path_to_folder:str):
    
    s3 = boto3.resource('s3')
    bucket = s3.Bucket(S3_BUCKET)

    object_keys = []
    # Filter by prefix to get objects in the 'folder'
    for obj in bucket.objects.filter(Prefix=path_to_folder):
        # print(obj.key)
        object_keys.append(obj.key)
    return object_keys

def concatenate_files(file_path_list:list):
    s3 = boto3.client("s3")
    combined_content = ''
    doc_types = [] 

    for i in file_path_list:
        # print("i:")
        # print(i)
        response = s3.get_object(Bucket=S3_BUCKET, Key=i)
        content = response["Body"].read().decode("utf-8")
        # print(content)
        combined_content = combined_content + "\n\n" + content

        # Extract document type from markdown header
        for line in content.splitlines():
            if line.lower().startswith('document type:'):
                doc_type = line.split(':', 1)[1].strip()
                if doc_type not in doc_types:
                    doc_types.append(doc_type)
                break

    return {'context': combined_content, 'document_types': doc_types}

def default_func(s3path):
    print("PATH PROVIDED:" + s3path)
    if LOCAL_MODE:
        return read_local_folder(s3path)
    else:
        file_list = list_s3_objects_in_folder(s3path)
        return concatenate_files(file_list)
#########################
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_counseling_overview",
            "description": "Retrieve general information about UPOU's Counseling and Guidance Program (CGP) — what it offers, who can access it, and how to contact the counseling office.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_counseling_support",
            "description": "Retrieve information about UPOU's psychosocial and mental health support resources, including the OSA Online Support Hub, intake forms, and the UP mental health directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_access",
            "description": "Retrieve general library access information: OPAC catalog, OpenAthens database login, Virtual Reference Service, helpdesk, and overall library FAQs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_borrowing",
            "description": "Retrieve information about borrowing physical books from the UPOU library: loan privileges by student type, borrowing limits, loan periods, renewal policies, and the Borrow & Request Portal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_services",
            "description": "Retrieve information about UPOU library research services: Document Delivery, Literature Search Service, subscribed academic databases, and the Referral Service.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_turnitin",
            "description": "Retrieve information about Turnitin access at UPOU: Draft Coach (via Google Docs) and the Similarity Check service for plagiarism and citation checking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_repository",
            "description": "Retrieve information about the UPLOAD institutional repository: who can deposit, how to create an account, how to apply for deposit authorization, and the submission process for theses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_visit",
            "description": "Retrieve information about visiting the UPOU library in person: how to book an appointment, operating hours, slot limits, and policies for non-UP users.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_student_conduct",
            "description": "Retrieve UPOU's official rules on student conduct and discipline, academic integrity policies, student rights, grievance procedures, and the UPOU Student Constitution.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_student_governance",
            "description": "Retrieve information about the UPOU University Student Council (USC): its structure, elected officers, and available student community spaces and platforms.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_student_org_recognition",
            "description": "Retrieve CASO guidelines for officially forming and registering a student organization at UPOU: eligibility, membership requirements, accreditation steps, and required documentation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The student's question"}
                },
                "required": ["query"]
            }
        }
    },
]
DIRECTORY_MAP = {
      "get_counseling_overview":     "counseling-services/overview/",
      "get_counseling_support":      "counseling-services/support/",
      "get_library_access":          "library-services/access/",
      "get_library_borrowing":       "library-services/borrowing/",
      "get_library_services":        "library-services/services/",
      "get_library_turnitin":        "library-services/turnitin/",
      "get_library_repository":      "library-services/repository/",
      "get_library_visit":           "library-services/visit/",
      "get_student_conduct":         "student-organizations/conduct/",
      "get_student_governance":      "student-organizations/governance/",
      "get_student_org_recognition": "student-organizations/resources/",
  }

def func_call(fn:str):
    # func_result = FUNCTION_MAP.get(fn)
    s3_path = DIRECTORY_MAP[fn.strip()]
    

    if s3_path is not None:
        # default_func(s3_path)
        # Dynamic function caller
        return default_func(s3_path)
        #return func_result(s3_path)
    else:
        return 'No function call was made'

def route_question(question: str):

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ["OPENAI_API_BASE"],
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        tools=TOOLS,
        tool_choice="auto"
    )

    tool_calls = response.choices[0].message.tool_calls
    print(f"[DEBUG] Tool calls: {tool_calls}")

    # print('type:')
    # print(type(response))
    # print(response)
    
    if not tool_calls:
        print("No directory matched. OpenAI responded directly:")
        print(response.choices[0].message.content)
        return {'context': '', 'document_types': []}

    combined_context = ''
    all_doc_types = []

    for tc in tool_calls:
        fn = tc.function.name
        func_call_result = func_call(fn)
        if func_call_result:
            combined_context += func_call_result['context']
            for dt in func_call_result['document_types']:
                if dt not in all_doc_types:
                    all_doc_types.append(dt)

    return {'context': combined_context, 'document_types': all_doc_types}


def lambda_handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
        user_message = body.get("message", "").strip()

        if not user_message:
            return _response(400, {"error": "message is required."})

        result = route_question(user_message)

        if not result['context']:
            return _response(200, {"context": "", "document_types": []})

        return _response(200, {
            "context": result['context'],
            "document_types": result['document_types']
        })

    except Exception as exc:
        print(f"Error: {exc}")
        return _response(500, {"error": "Something went wrong."})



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
