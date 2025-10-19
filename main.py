from flask import Flask, jsonify, render_template, request, redirect, url_for
import PIL.Image
from google import genai
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = genai.Client(api_key=os.getenv("GENAI_API_KEY"))

app = Flask(__name__, template_folder="templates")   
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        username = request.form.get("username") 
        password = request.form.get("password")  
        return redirect(url_for('chatbot'))
    return render_template('index.html')

@app.route('/chatbot', methods=['GET', 'POST'])
def chatbot():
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

            
        
        return render_template('chatbot.html' ,problems = problems)
    return render_template('chatbot.html')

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