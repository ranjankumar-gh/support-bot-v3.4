import requests
API = "http://localhost:8080/chat"
tests = [
    "Where is my order 145?",
    "When will my order 210 arrive?",
    "Has order 312 been delivered?",
    "I want to complain about late delivery.",
    "Please cancel order 450",
    "Check refund for order 312",
    "Update address for order 210",
    "Track shipment for order 145",
]
for t in tests:
    print(f"Input: {t}")
    try:
        r = requests.post(API, json={"message": t, "session_id": "demo"}, timeout=60)
        print("Raw:", r.text)
        try:
            print("Parsed:", r.json())
        except Exception as e:
            print("Parse error:", e)
    except Exception as e:
        print("HTTP error:", e)
    print("="*40)
