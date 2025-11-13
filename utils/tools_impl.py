from typing import Dict, Optional, List
from datetime import datetime
def lookup_order(order_id: str, orders: List[dict]) -> Optional[Dict]:
    return next((o for o in orders if o.get("order_id") == order_id), None)
def cancel_order(order_id: str, orders: List[dict]) -> Dict:
    order = lookup_order(order_id, orders)
    if not order:
        return {"error": f"Order {order_id} not found."}
    if order["status"].lower() in ["shipped", "delivered", "cancelled"]:
        return {"error": f"Order {order_id} cannot be cancelled — current status: {order['status']}."}
    order["status"] = "Cancelled"
    order["cancelled_at"] = datetime.now().isoformat()
    return {"message": f"Order {order_id} has been cancelled.", "order": order}
def check_refund(order_id: str, orders: List[dict]) -> Dict:
    order = lookup_order(order_id, orders)
    if not order:
        return {"error": f"Order {order_id} not found."}
    if order["status"].lower() != "delivered":
        return {"message": f"Order {order_id} is not delivered yet; refund not applicable."}
    if order.get("refund_issued"):
        return {"message": f"Refund already issued on {order['refund_date']}."}
    return {"message": f"Order {order_id} is eligible for refund. You can initiate it in your account portal."}
def update_address(order_id: str, new_address: str, orders: List[dict]) -> Dict:
    order = lookup_order(order_id, orders)
    if not order:
        return {"error": f"Order {order_id} not found."}
    if order["status"].lower() in ["delivered", "cancelled"]:
        return {"error": "Address cannot be updated after delivery or cancellation."}
    order["address"] = new_address
    order["address_updated_at"] = datetime.now().isoformat()
    return {"message": f"Address for order {order_id} updated.", "order": order}
def track_shipment(order_id: str, orders: List[dict]) -> Dict:
    order = lookup_order(order_id, orders)
    if not order:
        return {"error": f"Order {order_id} not found."}
    return {"tracking_info": f"Order {order_id} is currently {order['status']}. ETA {order['delivery_date']}."}
