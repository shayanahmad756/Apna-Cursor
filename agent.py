import os
import signal
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

load_dotenv()

# The agent may only touch files inside this folder
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "workspace").resolve()
ROOT.mkdir(parents=True, exist_ok=True)
SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__"}
MAX_CHARS = 8000  # keeps requests small for free-tier token limits


def safe_path(path: str) -> Path:
    full = (ROOT / path).resolve()
    if not full.is_relative_to(ROOT):
        raise ValueError("Path is outside the project folder")
    if full.name.startswith(".env"):
        raise ValueError("Secret files are off limits")
    return full


@tool
def list_files() -> str:
    """List all files in the project."""
    files = []
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        files += [str((Path(folder) / n).relative_to(ROOT)) for n in names]
    return "\n".join(files[:200]) or "The project is empty."


@tool
def read_file(path: str, start: int = 0) -> str:
    """Read a file. Use start (character offset) to read further into long files."""
    text = safe_path(path).read_text(encoding="utf-8")
    chunk = text[start:start + MAX_CHARS]
    if start + MAX_CHARS < len(text):
        chunk += f"\n...[truncated, continue with start={start + MAX_CHARS}]"
    return chunk


@tool
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """Replace old_text with new_text. To create a new file, pass an empty old_text."""
    file = safe_path(path)
    if old_text:
        content = file.read_text(encoding="utf-8")
        if content.count(old_text) != 1:
            return "old_text must match exactly once. Read the file and try again."
        updated = content.replace(old_text, new_text)
    elif file.exists():
        return "File already exists. Pass the old_text you want to replace."
    else:
        updated = new_text

    answer = interrupt(f"\n--- {path}\n- {old_text}\n+ {new_text}\n")
    if answer != "y":
        return "The user rejected this edit. Ask what they want instead."

    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(updated, encoding="utf-8")
    return f"Saved {path}"


def execute(command: str, timeout: int = 60) -> str:
    """Run a shell command in the project folder and return its output."""
    env = {k: v for k, v in os.environ.items()  # hide API keys from commands
           if not any(word in k.upper() for word in ("KEY", "TOKEN", "SECRET"))}
    proc = subprocess.Popen(
        command, shell=True, cwd=ROOT, env=env, text=True, errors="replace",
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        output, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":  # also stop child processes on Windows
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        output, _ = proc.communicate()
        output += f"\n[stopped after {timeout} seconds]"
    return f"Exit code {proc.returncode}\n{output[-4000:]}"


@tool
def run_command(command: str) -> str:
    """Run a terminal command in the project folder, e.g. to run code or tests.
    Commands cannot read keyboard input."""
    if interrupt(f"\n$ {command}\n") != "y":
        return "The user rejected this command."
    return execute(command)


tools = [list_files, read_file, edit_file, run_command]
llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)
llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)

SYSTEM = SystemMessage(content=(
    "You are a coding agent working inside one project folder. "
    "Look at the relevant files before editing them. Make small, focused edits. "
    "After changing code, run it to check it works. "
    f"The operating system is {'Windows' if os.name == 'nt' else 'Unix-like'}. "
    "When the task is done, briefly say what you changed."
))


# Plan mode can only look at files, never change them or run commands
planner = llm.bind_tools([list_files, read_file], parallel_tool_calls=False)

PLAN_SYSTEM = SystemMessage(content=(
    "You are in plan mode. Read the relevant files, then reply with a short numbered "
    "plan: which files you will change, what you will change and how you will test it. "
    "Do not make any changes. Wait for the user to approve the plan."
))


class State(MessagesState):
    plan_mode: bool
    open_file: str


def agent(state: State):
    planning = state.get("plan_mode", False)
    model, system = (planner, PLAN_SYSTEM) if planning else (llm_with_tools, SYSTEM)
    if name := state.get("open_file"):
        system = SystemMessage(content=system.content + (
            f" The user has '{name}' open in the editor. 'This file' or 'the code' "
            "means that file. It may have changed, so read it again before using it."
        ))
    return {"messages": [model.invoke([system] + state["messages"])]}


graph = StateGraph(State)
graph.add_node("agent", agent)
graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))
graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", tools_condition)
graph.add_edge("tools", "agent")
DB = Path(__file__).with_name("chats.db")  # chats survive restarts
memory = SqliteSaver(sqlite3.connect(DB, check_same_thread=False))
app = graph.compile(checkpointer=memory)


def new_config(thread_id: str | None = None):
    thread_id = thread_id or str(uuid.uuid4())
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 30}


if __name__ == "__main__":
    config = new_config()
    print(f"Working in {ROOT}. Type 'exit' to quit.")
    while (task := input("\nYou: ").strip()) != "exit":
        if not task:
            continue
        try:
            result = app.invoke({"messages": [("user", task)]}, config)
            while "__interrupt__" in result:
                print(result["__interrupt__"][0].value)
                answer = input("Approve? (y/n): ").strip().lower()
                result = app.invoke(Command(resume=answer), config)
            print("\nAgent:", result["messages"][-1].content)
        except Exception as error:
            print(f"\nError: {error}\nStarting a fresh conversation.")
            config = new_config()