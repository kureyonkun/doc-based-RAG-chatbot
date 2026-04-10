import json
import os
import boto3
from openai import OpenAI
import logging

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

S3_BUCKET = os.environ['S3_BUCKET_NAME']

logger.debug("S3_BUCKET=%s", S3_BUCKET)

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
# DOCUMENTS = {
#     "counseling-services/overview/counseling-guidelines-program.md": "Counseling program guidelines and overview",
#     "counseling-services/support/counseling-directory.md": "Counseling staff directory and contacts",
#     "counseling-services/support/counseling-support-hub.md": "Counseling support hub information",
#     "library-services/access/library-access-overview-helpdesk.md": "Library access overview and helpdesk",
#     "library-services/access/library-faqs.md": "Library frequently asked questions",
#     "library-services/access/library-use-and-access-policy.md": "Library use and access policy",
#     "library-services/borrowing/library-borrow-request-portal.md": "Library borrow request portal",
#     "library-services/borrowing/library-borrowing-privilege1.md": "Library borrowing privileges part 1",
#     "library-services/borrowing/library-borrowing-privilege2.md": "Library borrowing privileges part 2",
#     "library-services/borrowing/library-borrowing-privilege3.md": "Library borrowing privileges part 3",
#     "library-services/repository/library-apply-authorization-to-deposit-work.md": "How to apply for authorization to deposit work",
#     "library-services/repository/library-deposit-work-repository.md": "How to deposit work in the repository",
#     "library-services/repository/library-repository-deposit.md": "Repository deposit information",
#     "library-services/repository/library-signup-for-repository-account.md": "How to sign up for a repository account",
#     "library-services/repository/library-who-is-allowed-deposit-work.md": "Who is allowed to deposit work in the repository",
#     "library-services/services/library-document-delivery-service.md": "Library document delivery service",
#     "library-services/services/library-find-databases.md": "How to find library databases",
#     "library-services/services/library-literature-search-service.md": "Library literature search service",
#     "library-services/services/library-referral-service.md": "Library referral service",
#     "library-services/turnitin/library-turnitin-draft-coach.md": "Turnitin draft coach service",
#     "library-services/turnitin/library-turnitin-similarity-check.md": "Turnitin similarity check service",
#     "library-services/visit/library-book-your-visit.md": "How to book a library visit",
#     "student-organizations/conduct/student-conduct-discipline.md": "Student conduct and discipline policies",
#     "student-organizations/conduct/student-constitution.md": "Student constitution",
#     "student-organizations/governance/student-council.md": "Student council information",
#     "student-organizations/governance/student-spaces.md": "Student spaces information",
#     "student-organizations/resources/student-org-recognition-guide.md": "Student organization recognition guide",
# }

# TOOLS = [
#     {
#         "type": "function",
#         "function": {
#             "name": "get_document",
#             "description": (
#                 "Retrieve the full content of a UPOU knowledge base document from S3. "
#                 "Call this before answering to get accurate, up-to-date information. "
#                 "You may call it multiple times for different documents if needed."
#             ),
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "key": {
#                         "type": "string",
#                         "description": "The document key to retrieve.",
#                         "enum": list(DOCUMENTS.keys()),
#                     }
#                 },
#                 "required": ["key"],
#             },
#         },
#     }
# ]
## Supporting functions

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

    for i in file_path_list:
        print("i:")
        print(i)
        response = s3.get_object(Bucket=S3_BUCKET, Key=i)
        content = response["Body"].read().decode("utf-8")
        print(content)
        combined_content = combined_content + "\n\n" + content
    
    return combined_content

def default_func(s3path):

    print("PATH PROVIDED:" + s3path)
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
    logger.info('func_call called...')
    # func_result = FUNCTION_MAP.get(fn)
    s3_path = DIRECTORY_MAP[fn.strip()]
    
    logger.debug("S3 Path: %s", s3_path)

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
    result = ''

    tool_calls = response.choices[0].message.tool_calls

    # print('type:')
    # print(type(response))
    # print(response)
    
    if not tool_calls:
        print("No directory matched. OpenAI responded directly:")
        print(response.choices[0].message.content)
        return

    # print(f"Question : {question}")
    # print(f"Matched  : {len(tool_calls)} directory/directories\n")

    for tc in tool_calls:
        fn   = tc.function.name
        args = json.loads(tc.function.arguments)
        path = DIRECTORY_MAP.get(fn, "unknown")

        print(f"  Function  : {fn}")
        print(f"  Directory : {path}")
        print(f"  Query arg : {args.get('query')}")
        print()
        print('-------------------------')

        logger.debug("fn=%s", fn)
        logger.debug("Directory=%s", path)
        logger.debug("Query arg =%s", args.get('query'))

        func_call_result = func_call(fn)

        logger.debug("func_call_result=%s", func_call_result)

        if func_call_result is not None:
            result = result + str(func_call_result)
            logger.info("result: %s", result)
        else:
            return "No information is found in the knowledebase."
    return result

# def lambda_handler(event, context):
#     try:
#         body = json.loads(event.get("body") or "{}")
#     except (json.JSONDecodeError, TypeError):
#         return _response(400, {"error": "Invalid request body."})

#     user_message = (body.get("message") or "").strip()
#     if not user_message:
#         return _response(400, {"error": "message is required."})

#     client = OpenAI(
#         api_key=os.environ["OPENAI_API_KEY"],
#         base_url=os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1"),
#     )
#     s3     = boto3.client("s3")
#     bucket = os.environ["S3_BUCKET_NAME"]

#     try:
#         answer = _chat(client, s3, bucket, user_message)
#         return _response(200, {"response": answer})
#     except Exception as exc:
#         print(f"Error: {exc}")
#         return _response(500, {"error": "Something went wrong. Please try again."})

def lambda_handler(event, context):
    # Parse request body
    try:
        body = json.loads(event.get("body") or "{}")
    except (json.JSONDecodeError, TypeError):
        return _response(400, {"error": "Invalid request body."})

    user_message = (body.get("message") or "").strip()
    
    print('user_message:' + user_message)

    logger.debug("user_message=%s", user_message)
    logger.info("Function started")

    logger.info(
        "user_message",
        extra={
            "user_message": user_message,
            "request_id": context.aws_request_id,
        },
    )


    if not user_message:
        return _response(400, {"error": "message is required."})

    # client = OpenAI(
    #     api_key=os.environ["OPENAI_API_KEY"],
    #     base_url=os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1"),
    # )
    # vector_store_id = os.environ.get("OPENAI_VECTOR_STORE_ID", "")

    try:
        context_text = route_question(user_message) #_retrieve_context(client, vector_store_id, user_message)
        # answer       = _chat(client, user_message, context_text)
        # return _response(200, {"response": answer})

        logger.debug("context_text=%s", context_text)

        return _response(200, {"response": context_text})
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
