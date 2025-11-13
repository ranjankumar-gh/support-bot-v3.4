from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, List, Tuple, Any
import requests, json, re, os, time
from jinja2 import Environment, FileSystemLoader, select_autoescape
from chatml_validator import validate_messages
from utils.memory_manager import get_history, set_history
from utils.logger import log_chatml
from tools.registry import TOOLS

app = FastAPI(title="ACME ChatML Support Bot v3.4 (India Address)")
LLM_API = os.environ.get("LLM_API", "http://localhost:11434/api/chat")
MODEL = os.environ.get("LLM_MODEL", "qwen2.5:1.5b")
RECENCY_TURNS = int(os.environ.get("CHATML_RECENCY_TURNS", "10"))

env = Environment(loader=FileSystemLoader("templates"), autoescape=select_autoescape())
base_template = env.get_template("base.chatml")
order_template = env.get_template("order_status.chatml")
complaint_template = env.get_template("complaint.chatml")
general_template = env.get_template("general.chatml")
cancel_template = env.get_template("cancel_order.chatml")
refund_template = env.get_template("refund_status.chatml")
update_template = env.get_template("update_address.chatml")
track_template = env.get_template("track_shipment.chatml")

with open("data/orders.json","r",encoding="utf-8") as f:
    ORDERS: List[Dict] = json.load(f)

class ChatQuery(BaseModel):
    message: str
    session_id: Optional[str] = "default"

def detect_order_id(message: str) -> Optional[str]:
    m = re.search(r"\b\d{3,6}\b", message)
    return m.group() if m else None

def detect_intent(message: str, order_id: Optional[str]) -> str:
    m = message.lower()
    if any(x in m for x in ["complain", "not happy", "bad service", "escalate"]):
        return "complaint"
    if any(x in m for x in ["cancel", "call off", "abort"]) and order_id:
        return "cancel_order"
    if any(x in m for x in ["refund", "return"]) and order_id:
        return "refund_status"
    if "update address" in m and order_id:
        return "update_address"
    if any(x in m for x in ["track", "where is", "where's"]) and order_id:
        return "track_shipment"
    if order_id:
        return "order_status"
    return "general"

def find_order(order_id: Optional[str]) -> Optional[Dict]:
    if not order_id:
        return None
    return next((o for o in ORDERS if o.get("order_id") == order_id), None)

def role_injection_guard(text: str) -> bool:
    forbidden = ["<|system|>", "<|assistant|>", "<|meta|>", "<|tool|>"]
    return any(tag in text for tag in forbidden)

TOOL_BLOCK_RE = re.compile(r"<\|tool\|>\s*(.*?)\s*<\|end\|>", re.DOTALL)
CALL_RE = re.compile(r"^(?P<name>[a-zA-Z_][a-zA-Z0-9_]*)\((?P<args>.*)\)$")
ARG_RE = re.compile(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*\"([^\"]*)\"")

def extract_tool_calls(rendered: str) -> List[Tuple[str, Dict[str,str]]]:
    calls = []
    for block in TOOL_BLOCK_RE.findall(rendered):
        line = block.strip()
        m = CALL_RE.match(line)
        if not m:
            continue
        fn = m.group("name")
        args_str = m.group("args")
        kwargs = {k:v for k,v in ARG_RE.findall(args_str)}
        calls.append((fn, kwargs))
    return calls

def execute_tools(calls: List[Tuple[str, Dict[str, str]]]) -> List[Dict[str, Any]]:
    results = []
    for fn, kwargs in calls:
        func = TOOLS.get(fn)
        start = time.time()
        if not func:
            results.append({"error": f"Unknown tool: {fn}"})
            continue
        if "orders" in func.__code__.co_varnames and "orders" not in kwargs:
            res = func(orders=ORDERS, **{k:v for k,v in kwargs.items() if k != "orders"})
        else:
            res = func(**kwargs)  # type: ignore
        dur_ms = round((time.time()-start)*1000, 2)
        results.append({"tool": fn, "args": kwargs, "result": res, "duration_ms": dur_ms})
    return results

@app.post("/chat")
def chat(query: ChatQuery):
    try:
        if role_injection_guard(query.message):
            return {"reply": "⚠️ Message contains reserved role markers."}

        session_id = query.session_id or "default"
        order_id = detect_order_id(query.message)
        intent = detect_intent(query.message, order_id)
        order_info = find_order(order_id)

        system_content = base_template.render()

        if intent == "order_status":
            user_content = order_template.render(message=query.message, order_id=order_id, order_info=order_info or {})
        elif intent == "complaint":
            user_content = complaint_template.render(message=query.message)
        elif intent == "cancel_order":
            user_content = cancel_template.render(message=query.message, order_id=order_id)
        elif intent == "refund_status":
            user_content = refund_template.render(message=query.message, order_id=order_id)
        elif intent == "update_address":
            user_content = update_template.render(message=query.message, order_id=order_id)
        elif intent == "track_shipment":
            user_content = track_template.render(message=query.message, order_id=order_id)
        else:
            user_content = general_template.render(message=query.message)

        meta_content = f"Intent={intent} | OrderFound={bool(order_info)} | Session={session_id}"

        history = [m for m in get_history(session_id) if m.get("role") in ("user","assistant")]
        recency = RECENCY_TURNS * 2
        if recency > 0:
            history = history[-recency:]

        messages = [
            {"role": "system", "content": system_content},
            {"role": "meta", "content": meta_content},
            *history
        ]

        tool_calls = extract_tool_calls(user_content)
        tool_results = None
        if tool_calls:
            tool_results = execute_tools(tool_calls)
            messages.append({"role": "assistant", "content": json.dumps(tool_results, ensure_ascii=False)})
            user_content = TOOL_BLOCK_RE.sub("", user_content)

        messages.append({"role": "user", "content": user_content})

        validate_messages(messages)

        payload = {"model": MODEL, "messages": messages, "stream": False}
        resp = requests.post(LLM_API, json=payload, timeout=120)
        resp.raise_for_status()
        try:
            data = resp.json()
            reply = data.get("message", {}).get("content", "").strip()
        except Exception:
            reply = resp.text.strip()
        if not reply:
            reply = "⚠️ Empty model reply."

        history.append({"role": "user", "content": user_content})
        history.append({"role": "assistant", "content": reply})
        set_history(session_id, history)

        log_chatml({
            "session_id": session_id,
            "intent": intent,
            "order_id": order_id,
            "model": MODEL,
            "message_count": len(messages),
            "roles": [m["role"] for m in messages],
            "reply_length": len(reply),
            "tool_calls": tool_calls,
            "tool_results": tool_results,
        })
        return {"reply": reply}
    except Exception as e:
        return {"reply": f"⚠️ Internal Server Error: {e}"}

@app.get("/export/{session_id}")
def export_session(session_id: str):
    hist = get_history(session_id)
    return {"session_id": session_id, "history": hist}
