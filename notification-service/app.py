from flask import Flask, jsonify
import time

app = Flask(__name__)

notifications = [
    {"id": 1, "message": "Exam scheduled on August 1", "type": "academic", "priority": "high"},
    {"id": 2, "message": "Library closed tomorrow", "type": "library", "priority": "medium"},
    {"id": 3, "message": "Sports day on August 5", "type": "event", "priority": "low"},
    {"id": 4, "message": "Fee payment deadline August 10", "type": "finance", "priority": "high"},
    {"id": 5, "message": "Guest lecture on AI tomorrow", "type": "academic", "priority": "medium"}
]

@app.route('/')
def home():
    return jsonify({
        "service": "Notification Service",
        "status": "running",
        "message": "UNIVISION AI - Notification Service is active"
    })

@app.route('/notifications')
def get_notifications():
    time.sleep(0.05)
    return jsonify({
        "total_notifications": len(notifications),
        "notifications": notifications
    })

@app.route('/urgent')
def get_urgent():
    urgent = [n for n in notifications if n["priority"] == "high"]
    return jsonify({
        "total_urgent": len(urgent),
        "urgent_notifications": urgent
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "service": "notification-service"
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)