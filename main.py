from flask import Flask, jsonify, render_template, request, redirect, url_for, session
import PIL.Image
from google import genai
from dotenv import load_dotenv
import os
import json
import serial
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__, template_folder="templates")   

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatbot.db'
app.config['SECRET_KEY'] = 'f2a6c3e5b0f94b9e82c1a72dcbfe1f88'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    chats = db.relationship('Chat', backref='user', lazy=True)

class Chat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())
    problems = db.Column(db.Text)  
    answers = db.Column(db.Text)  
    score = db.Column(db.Integer)
    feedback = db.Column(db.Text)
client = genai.Client(api_key=os.getenv("GENAI_API_KEY"))




@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        username = request.form.get("username") 
        password = request.form.get("password")
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and check_password_hash(existing_user.password, password):
            session['user_id'] = existing_user.id
            return redirect(url_for('chatbot'))
        new_user = User(username=username, password=generate_password_hash(password, method='pbkdf2:sha256'))
        db.session.add(new_user)
        db.session.commit()
        session['username'] = username
        return redirect(url_for('chatbot'))
    return render_template('index.html')

@app.route('/chatbot', methods=['GET', 'POST'])
def chatbot():
    user_id = session.get('user_id')
    chats = []
    if user_id:
        chats = Chat.query.filter_by(user_id=user_id).order_by(Chat.timestamp.desc()).all()
    schooltopic = None
    if request.method == 'POST':
        schooltopic = request.form.get("schooltopic") or request.args.get("schooltopic")
    elif request.method == 'GET':
        schooltopic = request.args.get("schooltopic")
    if schooltopic:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=  f"""
            base on the given school topic please make some practice problems on the topic an answer key make 10 maximum. {schooltopic} store the practice problems in a json format like this
                [
                {{"question": "what is x^2=-1", "answer": "x=i"}},
                {{"question": "Another question here", "answer": "The corresponding answer here"}}
            ]
            """
        )
        
        
        

        global problems
        problems = []
        json_text = response.text.strip()


        if json_text.startswith('```json'):
            json_text = json_text[7:] 
        if json_text.endswith('```'):
            json_text = json_text[:-3]
            
        json_text = json_text.strip()
            
            
        problems = json.loads(json_text)
        problems = problems[:10]

            
        
        return render_template('chatbot.html' ,problems = problems, chats = chats)
    return render_template('chatbot.html')
@app.route('/user-status', methods=['POST'])

def user_status():
    data = request.get_json()
    status = data.get('status')
    print(f"User tab status: {status}") 
    try:
        ser =serial.Serial('/dev/tty.usbmodem14101', 9600, timeout=1)

        if status == 'hidden':
            ser.write(b'0') 
        elif status == 'visible' or status == 'active':
            ser.write(b'1')  
        ser.close()
    except Exception as e:
        print(f"Serial error: {e}")
    return '', 204
@app.route('/submit', methods = ['POST'])  
def submit_answers():
    x=0
    ans = []
    if request.method == 'POST':
        
        for i in range(len(problems)):
            user_answer = request.form.get(f'user_answer_{i}')
            ans.append(user_answer)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=  f"""
                The question is: {problems[i]['question']}
                The correct answer is: {problems[i]['answer']}
                The user's answer is: {user_answer}.
                output your response in a boolean if its correct out put as true and if its wrong output as false.
                """ 
            )
            if response.text == 'true':
                x+=1
    if x != 10:
        response = client.models.generate_content(
            model = "gemini-2.5-flash",
            contents = f"""
            The user got {x} out of 10 questions correct.
            using the their answers {ans} and the problems and key {problems} give feedback on what they can do better next time.
            keep the feedback consise under 50 words.
            """
        )
        


        return render_template('chatbot.html', score =x, feedback = response.text)


if __name__ == '__main__':
    app.run(debug=True)