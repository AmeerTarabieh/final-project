from flask import Flask, request, jsonify
from flask_cors import CORS
from ai_service import analyze_text

app = Flask(__name__)
CORS(app)

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    text = data.get("text", "")
    result = analyze_text(text)
    return jsonify(result)

if __name__ == "__main__":
    app.run(port=5000, debug=True)
