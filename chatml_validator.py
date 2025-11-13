from pydantic import BaseModel, Field, ValidationError
from typing import Literal, List, Dict, Any
ValidRole = Literal["system", "user", "assistant", "meta", "tool"]
class ChatMessage(BaseModel):
    role: ValidRole
    content: str = Field(min_length=1)
def validate_messages(messages: List[Dict[str, Any]]) -> None:
    if not isinstance(messages, list):
        raise ValueError("Messages must be a list.")
    for i, msg in enumerate(messages):
        try:
            ChatMessage(**msg)
        except ValidationError as e:
            raise ValueError(f"Invalid message at index {i}: {e}") from e
