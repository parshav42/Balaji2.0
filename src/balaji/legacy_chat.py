"""Keep the selected branch's stateless chat contract for its React client."""
from . import config, ollama_client


def chat_completion(messages: list[dict[str, str]]) -> str:
    bounded = messages[-config.MAX_HISTORY:]
    response = ollama_client.chat([{"role": "system", "content": "You are Balaji, a helpful local assistant."}, *bounded])
    content = response.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ollama_client.OllamaError("The local model returned an empty response.")
    return content
