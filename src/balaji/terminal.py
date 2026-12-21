"""Interactive local chat with streaming, cancellation and confirmed tool actions."""

from __future__ import annotations

from contextlib import closing

from . import agent, config, intents, storage
from .inference_types import Cancellation, Cancelled, InferenceError
from .mcp import client, dispatcher, state

MODEL = config.MODEL


def init_db():
    storage.init_db()
    state.recover()


def approve_in_terminal(name: str, args: dict) -> bool:
    print(f"\n[Permission needed] {name}: {args}")
    return input("Allow this action? [y/N]: ").strip().lower() in {"y", "yes"}


def ask_balaji(question: str, approval=approve_in_terminal) -> str:
    result = agent.ask(question, "terminal", approval)
    if notice := result.get("notice"):
        print(notice)
    return result["answer"]


def stream_answer(question: str) -> None:
    cancel = Cancellation()
    printed = ""
    try:
        with closing(agent.ask_stream(question, "terminal", approve_in_terminal, cancel=cancel)) as events:
            for event in events:
                if event["type"] == "notice":
                    print(f"\n{event['text']}")
                elif event["type"] == "token":
                    if not printed:
                        print("BALAJI: ", end="", flush=True)
                    print(event["text"], end="", flush=True)
                    printed += event["text"]
                elif event["type"] == "tool":
                    if printed:
                        print()
                    printed = ""
                    print("[Handling local tool request]")
                elif event["type"] == "tool_result":
                    print(event["text"])
                elif event["type"] == "done":
                    if not printed:
                        print("BALAJI:", event["answer"])
                    elif printed.strip() != event["answer"].strip():
                        print("\nBALAJI:", event["answer"])
                    else:
                        print()
    except (KeyboardInterrupt, Cancelled):
        cancel.cancel()
        print("\nGeneration stopped. You can ask another question.")
    except (InferenceError, ValueError) as exc:
        print(f"\n{'Incomplete reply. ' if printed else ''}{exc}")


def main() -> None:
    init_db()
    print(f"\nBALAJI — Personal AI Assistant | {config.MODEL}")
    print("/help | /time | /tasks | /memory | /search | /status | /reset | /exit\n")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not question:
            continue
        if question.lower() in {"/exit", "/quit"}:
            break
        if question.lower() == "/reset":
            storage.clear_history("terminal")
            print("Conversation cleared (saved tasks and memories retained).")
            continue
        if question.lower() == "/help":
            print("Ask questions or use local commands. Press Ctrl+C during generation to stop.")
            print(
                "Local commands: /time, /tasks, /task DESCRIPTION, /memory [KEYWORD], /remember FACT, /search QUERY, /status, /reset, /exit"
            )
            continue
        command, _, argument = question.partition(" ")
        try:
            if command in {"/task", "/remember"}:
                name, args = (
                    ("create_task", {"description": argument})
                    if command == "/task"
                    else ("remember_fact", {"fact": argument})
                )
                outcome = dispatcher.invoke(name, args, state.local_caller("terminal"), approval=approve_in_terminal)
                print(outcome.text)
                continue
            if (
                question.startswith("/")
                and (
                    direct := intents.route(
                        question, caller=state.local_caller("terminal"), approval=approve_in_terminal
                    )
                )
                is not None
            ):
                print(direct.text)
                continue
            stream_answer(question)
        except (KeyboardInterrupt, Cancelled):
            print("\nRequest cancelled.")
        except (InferenceError, ValueError) as exc:
            print(f"Error: {exc}")

    client.close_all()


if __name__ == "__main__":
    main()
