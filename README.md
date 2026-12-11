# Apna Cursor

A local code editor and AI coding assistant built with Streamlit, LangGraph,
and Groq.

## Features

- Chat with an agent that can read and edit project files.
- Review each file change or shell command before approving it.
- Switch between normal mode and plan mode.
- Edit files with Monaco and use an interactive terminal.
- Keep chat history in SQLite.

## Requirements

- Python 3.10 or newer
- A Groq API key

## Setup

```bash
git clone https://github.com/shayanahmad756/Apna-Cursor.git
cd Apna-Cursor
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_key_here
```

Start the application:

```bash
streamlit run app.py
```

The app uses the `workspace` directory by default. To use another project
directory:

```bash
streamlit run app.py -- "C:\path\to\project"
```

## Project files

- `agent.py` - LangGraph agent and tools
- `app.py` - Streamlit interface
- `editor.py` - Monaco editor
- `terminal.py` - Interactive terminal
- `history.py` - Chat history

## Security

The terminal and agent commands are not sandboxed. Review every command before
approval, and do not expose the application to untrusted users.
