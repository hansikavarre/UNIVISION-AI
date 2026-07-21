"""
UNIVISION AI - Load Test using synthetic student dataset

Simulates ~2000 students hitting student-service, canteen-service, and
notification-service concurrently, so you can see real CPU/memory load
(not a threshold hack) and watch your AI agent detect it live.

Run this in a SEPARATE terminal window from agent.py.
"""
import csv
import requests
import threading
import time
import random

STUDENT_URL = "http://localhost:5000"
CANTEEN_URL = "http://localhost:5001"
NOTIFICATION_URL = "http://localhost:5002"

DATASET_PATH = "students_dataset.csv"

# How aggressively to ramp up - start gentle, increase over time
RAMP_STAGES = [
    {"students_per_batch": 50,  "delay": 2.0, "label": "Light load"},
    {"students_per_batch": 200, "delay": 1.0, "label": "Moderate load"},
    {"students_per_batch": 500, "delay": 0.3, "label": "Heavy load"},
    {"students_per_batch": 2000, "delay": 0.05, "label": "Peak load (all students)"},
]


def load_students():
    students = []
    with open(DATASET_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            students.append(row)
    return students


def simulate_student_request(student):
    try:
        requests.get(f"{STUDENT_URL}/", timeout=2)
    except Exception:
        pass

    if student["uses_canteen"] == "True":
        try:
            requests.get(f"{CANTEEN_URL}/", timeout=2)
        except Exception:
            pass

    if student["notifications_enabled"] == "True":
        try:
            requests.get(f"{NOTIFICATION_URL}/", timeout=2)
        except Exception:
            pass


def run_stage(students, stage):
    print(f"\n=== {stage['label']}: {stage['students_per_batch']} students/batch, "
          f"{stage['delay']}s delay ===")

    batch = random.sample(students, min(stage["students_per_batch"], len(students)))
    threads = []

    for student in batch:
        t = threading.Thread(target=simulate_student_request, args=(student,))
        threads.append(t)
        t.start()
        time.sleep(stage["delay"] / len(batch))  # spread requests across the batch

    for t in threads:
        t.join()

    print(f"   Sent requests for {len(batch)} students in this stage.")


def main():
    students = load_students()
    print(f"Loaded {len(students)} synthetic students from dataset.")
    print("Starting ramp-up load test. Watch your agent.py terminal and Grafana.")
    print("Press Ctrl+C to stop early.\n")

    try:
        for stage in RAMP_STAGES:
            run_stage(students, stage)
            time.sleep(3)  # brief pause between stages so agent.py scans can catch each stage

        print("\nLoad test complete. Let agent.py keep scanning to watch recovery.")

    except KeyboardInterrupt:
        print("\nLoad test stopped by user.")


if __name__ == "__main__":
    main()