import os
import signal
import subprocess
import threading

import streamlit as st

import agent as brain


class Shell:
    """One long-running shell, so programs can ask for input and cd is remembered."""

    def __init__(self):
        windows = os.name == "nt"
        env = {k: v for k, v in os.environ.items()  # hide API keys
               if not any(word in k.upper() for word in ("KEY", "TOKEN", "SECRET"))}
        env.update(PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")  # show prompts at once
        self.proc = subprocess.Popen(
            ["cmd.exe", "/q", "/k"] if windows else ["bash"],
            cwd=brain.ROOT, env=env, bufsize=0, start_new_session=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        self.output = ""
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        while chunk := self.proc.stdout.read(1024):
            text = chunk.decode("utf-8", errors="replace").replace("\r", "")
            self.output = (self.output + text)[-5000:]

    def send(self, line: str):
        self.output += f"> {line}\n"
        self.proc.stdin.write((line + "\n").encode("utf-8"))

    def stop(self):
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)
        elif self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGKILL)


@st.cache_resource
def get_shell() -> Shell:
    return Shell()


def restart():
    get_shell().stop()
    get_shell.clear()


@st.fragment(run_every=1)  # refresh the output every second
def terminal():
    if get_shell().proc.poll() is not None:  # the shell was closed
        get_shell.clear()
    shell = get_shell()
    st.code("\n".join(shell.output.splitlines()[-25:]) or "Ready.", language=None)
    with st.form("terminal", clear_on_submit=True):
        line = st.text_input("Type a command or an answer, then press Enter",
                             placeholder="python calculator.py")
        if st.form_submit_button("Send"):
            shell.send(line)
    st.button("Restart terminal", on_click=restart)