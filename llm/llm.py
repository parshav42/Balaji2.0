from openai import OpenAI

app = OpenAI(base_url="http://127.0.0.1:11434/v1", api_key="ollama")


def chat_completion(messages: list[dict[str, str]]) -> str:
    response = app.chat.completions.create(
        model="qwen3:1.7b",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            *messages,
        ],
    )
    content = response.choices[0].message.content
    if content is None:
        raise RuntimeError("The local LLM returned an empty response.")
    return content
