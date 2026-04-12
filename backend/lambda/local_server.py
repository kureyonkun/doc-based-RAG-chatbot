#for testing
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import chat_handler

app = Flask(__name__)
CORS(app)

@app.route("/chat", methods=["POST"])
def chat():
    event = {"body": json.dumps(request.get_json())}
    result = chat_handler.lambda_handler(event, {})
    return jsonify(json.loads(result["body"])), result["statusCode"]

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    print("Starting local server on http://localhost:8000")
    app.run(port=8000, debug=True)