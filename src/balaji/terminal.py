"""BALAJI terminal mode: python balaji.py"""
from balaji import config, storage, agent, tools
from balaji.ollama_client import OllamaError

MODEL = config.MODEL

def init_db():
    storage.init_db()

def approve_in_terminal(name: str, args: dict) -> bool:
    print(f"\n[Permission needed] {name}: {args}")
    return input("Allow this action? [y/N]: ").strip().lower() in {"y", "yes"}

def ask_balaji(question: str, approval=approve_in_terminal) -> str:
    return agent.ask(question, "terminal", approval)["answer"]

def main() -> None:
    init_db()
    print(f"\nBALAJI — Personal AI Assistant | {config.MODEL}")
    print("/help | /time | /tasks | /memory | /reset | /exit\n")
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
            print("Ask questions, request tasks, search memories, or ask about uploaded documents.")
            print("Local commands: /time, /tasks, /task DESCRIPTION, /memory [KEYWORD], /remember FACT, /reset, /exit")
            continue
        command, _, argument = question.partition(" ")
        if command == "/time":
            print(tools.get_current_time())
            continue
        if command == "/tasks":
            print(tools.list_tasks())
            continue
        if command == "/memory":
            print(tools.search_memory(argument))
            continue
        if command in {"/task", "/remember"}:
            name, args = ("create_task", {"description": argument}) if command == "/task" else ("remember_fact", {"fact": argument})
            if approve_in_terminal(name, args):
                print(tools.execute_tool(name, args))
            else:
                print("Request rejected.")
            continue
        try:
            print("BALAJI:", ask_balaji(question), "\n")
        except (OllamaError, ValueError) as exc:
            print("Error:", exc)

if __name__ == "__main__":
    main()
