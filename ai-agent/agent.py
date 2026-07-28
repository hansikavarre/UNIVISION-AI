import os
import subprocess
import requests
import json
import time
import numpy as np
from datetime import datetime
from collections import deque
from twilio.rest import Client
from sklearn.linear_model import LinearRegression

PROMETHEUS_URL = "http://localhost:9090"

TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = "whatsapp:+14155238886"
TWILIO_WHATSAPP_TO = "whatsapp:+919959696359"

if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
    print("⚠️  Twilio credentials not set — WhatsApp alerts disabled")
    twilio_client = None
else:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

last_alert_time = {}
ALERT_COOLDOWN_SECONDS = 300

last_restart_time = {}
RESTART_COOLDOWN_SECONDS = 300

history_length = 10
POD_NAMES = ["student-service", "canteen-service", "notification-service"]
cpu_history = {pod: deque(maxlen=history_length) for pod in POD_NAMES}
memory_history = {pod: deque(maxlen=history_length) for pod in POD_NAMES}

PREDICTION_CPU_THRESHOLD = 80
PREDICTION_MEMORY_THRESHOLD = 100

def load_schedule_config(path="schedule_config.json"):
    with open(path, "r") as f:
        return json.load(f)

schedule_config = load_schedule_config()
last_schedule_check = 0
SCHEDULE_CHECK_INTERVAL = 300


def predict_next_value(history):
    if len(history) < 4:
        return None
    X = np.arange(len(history)).reshape(-1, 1)
    y = np.array(history)
    model = LinearRegression()
    model.fit(X, y)
    next_point = np.array([[len(history)]])
    prediction = model.predict(next_point)[0]
    return round(max(prediction, 0), 2)


def restart_pod(pod_name):
    now = time.time()
    if now - last_restart_time.get(pod_name, 0) < RESTART_COOLDOWN_SECONDS:
        return False
    try:
        result = subprocess.run(
            ["kubectl", "rollout", "restart", f"deployment/{pod_name}"],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            last_restart_time[pod_name] = now
            print(f"   🔄 Self-healing: restarted {pod_name}")
            return True
        else:
            print(f"   ❌ Restart failed for {pod_name}: {result.stderr}")
            return False
    except Exception as e:
        print(f"   ❌ Restart error for {pod_name}: {e}")
        return False


def send_whatsapp_alert(pod_name, result, students_affected, health_score, restarted=False):
    if twilio_client is None:
        return
    now = time.time()
    if now - last_alert_time.get(pod_name, 0) < ALERT_COOLDOWN_SECONDS:
        return

    action_line = "🔄 Auto-restart triggered" if restarted else f"Action: {result['recommendation']}"

    message_body = (
        f"🚨 UNIVISION AI ALERT 🚨\n"
        f"Pod: {pod_name}\n"
        f"Status: {result['status']}\n"
        f"CPU: {result['cpu_percent']}%\n"
        f"Memory: {result['memory_mb']} MB\n"
        f"Students affected: {students_affected}\n"
        f"University Health Score: {health_score}/100\n"
        f"{action_line}"
    )

    try:
        twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_WHATSAPP_FROM,
            to=TWILIO_WHATSAPP_TO
        )
        last_alert_time[pod_name] = now
        print(f"   📲 WhatsApp alert sent for {pod_name}")
    except Exception as e:
        print(f"   ❌ WhatsApp alert failed: {e}")


def get_pod_cpu(pod_name):
    query = f'sum(rate(container_cpu_usage_seconds_total{{pod=~"{pod_name}.*"}}[1m]))'
    try:
        response = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": query})
        data = response.json()
        if data["data"]["result"]:
            return float(data["data"]["result"][0]["value"][1]) * 100
        return 0.0
    except:
        return 0.0


def get_pod_memory(pod_name):
    query = f'sum(container_memory_usage_bytes{{pod=~"{pod_name}.*"}}) / 1024 / 1024'
    try:
        response = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": query})
        data = response.json()
        if data["data"]["result"]:
            return float(data["data"]["result"][0]["value"][1])
        return 0.0
    except:
        return 0.0


def analyze_pod(pod_name, cpu, memory):
    issues = []
    status = "HEALTHY"

    if cpu > 0.05:
        issues.append(f"CRITICAL: CPU very high ({cpu:.1f}%)")
        status = "CRITICAL"
    elif cpu > 0.03:
        issues.append(f"WARNING: CPU moderate ({cpu:.1f}%)")
        if status != "CRITICAL":
            status = "WARNING"

    if memory > 30:
        issues.append(f"CRITICAL: Memory very high ({memory:.1f}MB)")
        status = "CRITICAL"
    elif memory > 27:
        issues.append(f"WARNING: Memory moderate ({memory:.1f}MB)")
        if status != "CRITICAL":
            status = "WARNING"

    if status == "CRITICAL":
        recommendation = f"Immediately restart {pod_name}!"
    elif status == "WARNING":
        recommendation = f"Monitor {pod_name} closely"
    else:
        recommendation = f"{pod_name} is running smoothly"

    return {
        "pod": pod_name,
        "cpu_percent": round(cpu, 2),
        "memory_mb": round(memory, 2),
        "status": status,
        "issues": issues,
        "recommendation": recommendation,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


def calculate_student_impact(pod_name, status):
    impact = {
        "student-service": 800,
        "canteen-service": 500,
        "notification-service": 300
    }
    affected = impact.get(pod_name, 0)
    if status == "HEALTHY":
        return 0
    return affected


def check_dependencies():
    return {
        "student-service": [],
        "canteen-service": ["student-service"],
        "notification-service": ["student-service", "canteen-service"]
    }


def calculate_health_score(results):
    total = len(results)
    healthy = len([r for r in results if r["status"] == "HEALTHY"])
    return int((healthy / total) * 100)


def get_current_mode(config):
    now = datetime.now()
    current_time = now.time()

    def in_range(start_str, end_str):
        start = datetime.strptime(start_str, "%H:%M").time()
        end = datetime.strptime(end_str, "%H:%M").time()
        if start <= end:
            return start <= current_time <= end
        else:
            return current_time >= start or current_time <= end

    exam = config["exam_period"]
    exam_start = datetime.strptime(exam["start_date"], "%Y-%m-%d").date()
    exam_end = datetime.strptime(exam["end_date"], "%Y-%m-%d").date()
    if exam_start <= now.date() <= exam_end:
        return "exam"

    if in_range(config["night_start"], config["night_end"]):
        return "night"

    if in_range(config["lunch_start"], config["lunch_end"]):
        return "lunch"

    return "normal"


def scale_deployment(service_name, replicas):
    try:
        subprocess.run(
            ["kubectl", "scale", f"deployment/{service_name}", f"--replicas={replicas}"],
            check=True, capture_output=True, text=True, timeout=30
        )
    except Exception as e:
        print(f"   ❌ Scaling error for {service_name}: {e}")


def adjust_scaling_for_schedule(config):
    mode = get_current_mode(config)
    targets = config["replica_targets"]
    services = config["services"]

    if mode == "night":
        for svc in POD_NAMES:
            scale_deployment(svc, targets["night"])
        print(f"🌙 Night mode active — all services scaled to {targets['night']}")

    elif mode == "lunch":
        scale_deployment(services["lunch_scale_target"], targets["peak"])
        print(f"🍽️ Lunch mode — {services['lunch_scale_target']} pre-scaled to {targets['peak']}")

    elif mode == "exam":
        scale_deployment(services["exam_scale_target"], targets["peak"])
        print(f"📝 Exam mode — {services['exam_scale_target']} pre-scaled to {targets['peak']}")

    else:
        for svc in POD_NAMES:
            scale_deployment(svc, targets["normal"])
        print(f"🕒 Normal mode — all services at {targets['normal']} replica(s)")


def run_ai_agent():
    global last_schedule_check
    pods = POD_NAMES

    print("=" * 60)
    print("🤖 UNIVISION AI — University Nervous System")
    print("=" * 60)

    while True:
        print(f"\n📊 Scan at {datetime.now().strftime('%H:%M:%S')}")
        print("-" * 60)

        all_results = []
        total_students_affected = 0

        for pod in pods:
            cpu = get_pod_cpu(pod)
            memory = get_pod_memory(pod)
            result = analyze_pod(pod, cpu, memory)

            cpu_history[pod].append(cpu)
            memory_history[pod].append(memory)
            predicted_cpu = predict_next_value(list(cpu_history[pod]))
            predicted_memory = predict_next_value(list(memory_history[pod]))
            result["predicted_cpu"] = predicted_cpu
            result["predicted_memory"] = predicted_memory

            students_affected = calculate_student_impact(pod, result["status"])
            result["students_affected"] = students_affected
            total_students_affected += students_affected
            all_results.append(result)

            status_emoji = "✅" if result["status"] == "HEALTHY" else "⚠️" if result["status"] == "WARNING" else "🚨"
            print(f"\n{status_emoji} Pod: {pod}")
            print(f"   CPU: {result['cpu_percent']}%")
            print(f"   Memory: {result['memory_mb']} MB")
            print(f"   Status: {result['status']}")
            print(f"   Students affected: {students_affected}")
            print(f"   💡 {result['recommendation']}")

            if result["issues"]:
                for issue in result["issues"]:
                    print(f"   ❗ {issue}")

            if predicted_cpu is not None and predicted_cpu > PREDICTION_CPU_THRESHOLD and result["status"] != "CRITICAL":
                print(f"   🔮 Prediction: {pod} CPU trending toward {predicted_cpu}% — may go CRITICAL soon")
            if predicted_memory is not None and predicted_memory > PREDICTION_MEMORY_THRESHOLD and result["status"] != "CRITICAL":
                print(f"   🔮 Prediction: {pod} memory trending toward {predicted_memory}MB — may go CRITICAL soon")

        print("\n🗺️  Dependency Map:")
        deps = check_dependencies()
        for service, depends_on in deps.items():
            if depends_on:
                print(f"   {service} → depends on → {', '.join(depends_on)}")
            else:
                print(f"   {service} → standalone")

        health_score = calculate_health_score(all_results)
        print(f"\n🏥 University Health Score: {health_score}/100")

        if time.time() - last_schedule_check >= SCHEDULE_CHECK_INTERVAL:
            adjust_scaling_for_schedule(schedule_config)
            last_schedule_check = time.time()

        for result in all_results:
            if result["status"] == "CRITICAL":
                was_restarted = restart_pod(result["pod"])
                send_whatsapp_alert(result["pod"], result, result["students_affected"], health_score, restarted=was_restarted)

        critical_pods = [r for r in all_results if r["status"] == "CRITICAL"]
        warning_pods = [r for r in all_results if r["status"] == "WARNING"]

        print("\n📢 Overall System Status:")
        if critical_pods:
            print(f"   🚨 CRITICAL — {len(critical_pods)} pod(s) in danger!")
            print(f"   👥 {total_students_affected} students affected!")
            for p in critical_pods:
                print(f"   → Fix {p['pod']} immediately!")
        elif warning_pods:
            print(f"   ⚠️ WARNING — {len(warning_pods)} pod(s) need attention")
        else:
            print("   ✅ All systems running smoothly!")
            print(f"   👥 0 students affected")

        print("\n⏳ Next scan in 30 seconds...")
        print("=" * 60)
        time.sleep(30)


if __name__ == "__main__":
    run_ai_agent()