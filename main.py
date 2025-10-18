from flask import Flask, jsonify,render_template,request
import PIL.Image
from google import genai
from dotenv import load_dotenv
import os


load_dotenv()

#client = genai.Client(api_key=os.getenv("GENAI_API_KEY"))

app = Flask(__name__, template_folder="templates")   
@app.route('/', methods=['GET', 'POST'])
def home():
    status = None
    if request.method == 'POST' and request.is_json:
        data = request.get_json()
        status = data.get("status")
        
        print(status)
    return render_template('index.html', status=status)

@app.route('/user-status', methods=['POST'])
def user_status():
    if request.is_json:
        data = request.get_json()
        status = data.get("status")
        print(status)
        return jsonify({'message': 'Status received', 'status': status}), 200
    return jsonify({'error': 'Invalid request'}), 400

if __name__ == '__main__':
    app.run(debug=True)