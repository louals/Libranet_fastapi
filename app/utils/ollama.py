import httpx

OLLAMA_API_URL = "http://localhost:11434"

async def ollama_classify(prompt: str) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{OLLAMA_API_URL}/v1/models/llama3.2:latest/completions",
            json={"prompt": prompt, "max_tokens": 50}
        )
        response.raise_for_status()
        data = response.json()
        # Ollama response format: extract generated text
        return data["choices"][0]["message"]["content"]