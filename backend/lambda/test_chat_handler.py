from chat_handler import lambda_handler

if __name__ == "__main__":
    sample_event = {
        "message": "What is in getting-started?"
    }

    result = lambda_handler(sample_event, None)
    print(result)