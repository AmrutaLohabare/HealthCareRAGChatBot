
import requests

questions = [
    "How can I view and pay my hospital bills?",
    "How can I request a copy of my medical records?",
    "What should I do if I miss my appointment?"
]

for q in questions:
    response = requests.post(
        "http://localhost:8000/chat",
        json={"question": q})
    response.raise_for_status()
    answer = response.json()["answer"]
    print("Q:", q)
    print("A:", answer)