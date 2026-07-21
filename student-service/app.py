from flask import Flask, jsonify
import random
import time

app = Flask(__name__)

students = [
    {"id": 1, "name": "Ravi Kumar", "attendance": "85%", "result": "Pass"},
    {"id": 2, "name": "Priya Singh", "attendance": "92%", "result": "Pass"},
    {"id": 3, "name": "Amit Patel", "attendance": "78%", "result": "Pass"},
    {"id": 4, "name": "Sneha Reddy", "attendance": "95%", "result": "Pass"},
    {"id": 5, "name": "Arjun Sharma", "attendance": "60%", "result": "Fail"}
]

@app.route('/')
def home():
    return jsonify({
        "service": "Student Service",
        "status": "running",
        "message": "UNIVISION AI - Student Service is active"
    })

@app.route('/students')
def get_students():
    time.sleep(0.1)
    return jsonify({
        "total_students": len(students),
        "students": students
    })

@app.route('/attendance')
def get_attendance():
    return jsonify({
        "average_attendance": "82%",
        "students": students
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "service": "student-service"
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)