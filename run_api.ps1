param([int]$Port=8080)
uvicorn app:app --reload --port $Port
