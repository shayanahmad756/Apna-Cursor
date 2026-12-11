import zlib

import streamlit as st
from streamlit_monaco import st_monaco

import agent as brain

def create_file():
    name = st.session_state.new_name.strip()
    if not name:
        return
    try:
        path = brain.safe_path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)  # never overwrites existing content
        st.session_state.open_file = str(path.relative_to(brain.ROOT))
        st.session_state.new_name = ""
    except (ValueError, OSError) as error:
        st.toast(f"Can't create that file: {error}")


def editor(name: str):
    """Show a file in Monaco and return the typed code if it isn't saved yet."""
    st.subheader(name)
    try:
        path = brain.safe_path(name)
        code = path.read_text(encoding="utf-8")
    except (ValueError, OSError) as error:
        st.info(f"Can't open this file: {error}")
        return

    content = st_monaco(
        value=code,
        # the tiny fraction makes each file get its own editor
        height=f"500.{zlib.crc32(name.encode())}px",
        language="plaintext",  # no syntax colors
        theme="hc-black",      # white text on black
        minimap=True,
    )
    if content is not None:
        content = content.replace("\r\n", "\n")  # avoid doubled line breaks on Windows
    changed = content is not None and content != code
    if st.button("Save file", type="primary", disabled=not changed):
        path.write_text(content, encoding="utf-8")
        st.rerun()
    if changed:
        st.caption("Unsaved changes. Sending a message saves them. Save before switching files.")
        return content