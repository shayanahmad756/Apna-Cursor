import difflib

import streamlit as st
from langgraph.types import Command

import agent as brain  # agent.py must be in the same folder
import history
from editor import create_file, editor
from terminal import terminal

st.set_page_config(page_title="Code agent", layout="wide")

if "config" not in st.session_state:
    st.session_state.config = brain.new_config()
config = st.session_state.config
chat_id = config["configurable"]["thread_id"]


def open_chat(thread_id=None):
    st.session_state.config = brain.new_config(thread_id)


def delete_chat(thread_id):
    history.delete(thread_id)
    open_chat()


def run(payload):
    """Send a task or an approval to the agent, streaming the reply."""
    if unsaved is not None:  # save what you typed so the agent can read it
        brain.safe_path(selected).write_text(unsaved, encoding="utf-8")
    try:
        with st.spinner("Working..."):
            box, text, current = None, "", None
            for chunk, meta in brain.app.stream(payload, config, stream_mode="messages"):
                if meta["langgraph_node"] == "tools":
                    st.caption(f"Finished {chunk.name}")
                elif chunk.content:
                    if chunk.id != current:  # a new reply gets its own bubble
                        box, text, current = st.chat_message("assistant").empty(), "", chunk.id
                    text += chunk.content
                    box.markdown(text)
    except Exception as error:
        st.session_state.error = f"{error}\n\nTry again, or start a new chat."
    st.rerun()


snapshot = brain.app.get_state(config)
messages = snapshot.values.get("messages", [])
waiting = bool(snapshot.interrupts)  # True while an action needs approval

left, middle, right = st.columns([1, 3, 2], border=True)

# Pane 1: chat history
with left:
    st.subheader("Chats")
    st.button("New chat", on_click=open_chat, use_container_width=True)
    with st.container(height=450):
        chats = history.all_chats()
        if not chats:
            st.caption("Your chats will appear here.")
        for thread_id, title in chats:
            st.button(title, key=thread_id, on_click=open_chat, args=(thread_id,),
                      type="primary" if thread_id == chat_id else "secondary",
                      use_container_width=True)
    if any(thread_id == chat_id for thread_id, _ in chats):
        st.button("Delete this chat", on_click=delete_chat, args=(chat_id,))

# Pane 2: IDE
with middle:
    listing = brain.list_files.invoke({})
    files = [] if listing == "The project is empty." else listing.splitlines()
    pick, new = st.columns(2)
    selected = pick.selectbox("Open a file", files, index=None, key="open_file",
                              placeholder="Choose a file" if files else "No files yet")
    new.text_input("New file", placeholder="main.py, then Enter",
                   key="new_name", on_change=create_file)
    unsaved = None
    if selected:
        unsaved = editor(selected)
    else:
        st.info("Open or create a file to start editing.")
    with st.expander("Terminal"):
        terminal()

# Pane 3: agent chat
with right:
    st.subheader("Agent")
    plan_mode = st.toggle("Plan mode", help="Get a plan to approve before any changes")
    box_area = st.container(height=450)
    with box_area:
        if not messages:
            st.write("Describe a change, for example: create calculator.py with add and subtract.")
        for message in messages:
            if message.type == "human":
                st.chat_message("user").write(message.content)
            elif message.type == "ai":
                with st.chat_message("assistant"):
                    if message.content:
                        st.write(message.content)
                    for call in message.tool_calls:
                        st.caption(f"{call['name']} {call['args'].get('path') or call['args'].get('command', '')}")

        if "error" in st.session_state:
            st.error(st.session_state.pop("error"))

        if waiting:
            call = messages[-1].tool_calls[0]
            args = call["args"]
            with st.container(border=True):
                if call["name"] == "run_command":
                    st.write("Run this command?")
                    st.code(args["command"], language="bash")
                    approve, reject = "Run command", "Reject command"
                else:
                    diff = difflib.unified_diff(
                        args["old_text"].splitlines(), args["new_text"].splitlines(),
                        fromfile=args["path"], tofile=args["path"], lineterm="")
                    st.write(f"Apply this edit to **{args['path']}**?")
                    st.code("\n".join(diff), language="diff")
                    approve, reject = "Apply edit", "Reject edit"
                yes, no = st.columns(2)
                if yes.button(approve, type="primary", use_container_width=True):
                    run(Command(resume="y"))
                if no.button(reject, use_container_width=True):
                    run(Command(resume="n"))

        last = messages[-1] if messages else None
        if (snapshot.values.get("plan_mode") and not snapshot.next
                and last and last.type == "ai" and not last.tool_calls):
            if st.button("Build this plan", type="primary"):
                run({"messages": [("user", "Implement the plan.")], "plan_mode": False,
                     "open_file": selected or ""})

    task = st.chat_input("What should I change?", disabled=waiting)

if task:
    history.remember(chat_id, task)
    box_area.chat_message("user").write(task)
    with box_area:
        run({"messages": [("user", task)], "plan_mode": plan_mode,
             "open_file": selected or ""})