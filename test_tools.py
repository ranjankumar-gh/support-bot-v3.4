import requests, time
API = "http://localhost:8080/chat"
sid = "tools-demo"
def ask(msg):
    print(">", msg)
    r = requests.post(API, json={"message": msg, "session_id": sid}, timeout=60)
    print("<", r.text)
    time.sleep(0.4)
print("=== Demo: lookup_order ===")
ask("Where is my order 145?")
print("\n=== Demo: cancel_order ===")
ask("Please cancel order 450")
print("\n=== Demo: check_refund ===")
ask("Can I get a refund for order 312?")
print("\n=== Demo: update_address ===")
ask("Update address for order 210")
print("\n=== Demo: track_shipment ===")
ask("Track shipment for order 145")
print("\n=== Export history ===")
print(requests.get(f"http://localhost:8080/export/{sid}", timeout=30).text)
