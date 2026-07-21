from flask import Flask, jsonify
import time

app = Flask(__name__)

menu = [
    {"id": 1, "item": "Idly", "price": 20, "available": True},
    {"id": 2, "item": "Dosa", "price": 30, "available": True},
    {"id": 3, "item": "Rice Bowl", "price": 50, "available": True},
    {"id": 4, "item": "Chapati", "price": 25, "available": False},
    {"id": 5, "item": "Tea", "price": 10, "available": True}
]

orders = []

@app.route('/')
def home():
    return jsonify({
        "service": "Canteen Service",
        "status": "running",
        "message": "UNIVISION AI - Canteen Service is active"
    })

@app.route('/menu')
def get_menu():
    time.sleep(0.1)
    return jsonify({
        "total_items": len(menu),
        "menu": menu
    })

@app.route('/orders')
def get_orders():
    return jsonify({
        "total_orders": len(orders),
        "orders": orders
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "service": "canteen-service"
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)