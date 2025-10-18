from flask import Flask, jsonify,render_template
import PIL.Image
from google import genai
from dotenv import load_dotenv
app = Flask(__name__, template_folder="templates")   
@app.route('/') 
def home():
    return jsonify{{}}

if __name__ == '__main__':
    app.run(debug=True)