"""Local models — use Ollama through Dvara (no provider key needed).

The name is for the open-source stack in docker-compose/ollama. On a stack with Flightdeck,
send the name you added to the cluster, such as llama3.2.
"""
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("DVARA_API_KEY", "any-key"),
    base_url="http://localhost:8080/v1"
)

response = client.chat.completions.create(
    model="ollama/llama3.2",
    messages=[{"role": "user", "content": "What is the capital of India?"}]
)
print(response.choices[0].message.content)
