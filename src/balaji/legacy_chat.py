"""Keep the React client's stateless JSON reply contract."""
from . import inference, intents
from .inference_types import Cancellation, InvalidResponse
from .mcp.types import Caller


def chat_completion(messages: list[dict[str, str]], *, cancel: Cancellation | None = None, caller: Caller | None = None) -> str:
    cancel = cancel or Cancellation()
    if messages and (direct := intents.route(messages[-1]["content"], cancel, caller=caller, defer=False)) is not None:
        return direct.text
    turn = inference.Turn(cancel)
    response = inference.chat([{"role": "system", "content": "You are Balaji, a helpful local assistant."},
                               *messages], turn=turn)
    content = response.get("content")
    cancel.check()
    if not isinstance(content, str) or not content.strip():
        raise InvalidResponse("The local model returned an empty response. Try again.")
    if notice := turn.take_notice():
        return f"{notice}\n\n{content}"
    return content
