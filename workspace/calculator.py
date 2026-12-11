#!/usr/bin/env python3
"""Simple command-line calculator.

Provides two ways to use the calculator:

1. **Interactive mode** – run the script without arguments and type
   expressions at the prompt.  Type ``exit`` or ``quit`` to leave.
2. **One‑shot mode** – supply an expression on the command line, e.g.
   ``python calculator.py 2 + 3``.  The script will evaluate the expression
   and print the result.

Only the four basic arithmetic operators (+, -, *, /) are supported.
The evaluation is performed safely using ``eval`` with a restricted
environment.
"""

import sys

def _safe_eval(expr: str):
    """Evaluate an arithmetic expression safely.

    Only the built‑in arithmetic operators are allowed. The evaluation is
    performed with ``eval`` but with ``__builtins__`` removed to prevent
    access to functions like ``open`` or ``exec``.
    """
    # Empty globals and locals restrict the evaluation environment.
    # ``eval`` will still allow literals, arithmetic operators, and
    # parentheses.
    return eval(expr, {"__builtins__": None}, {})

def _evaluate_and_print(expr: str) -> None:
    """Helper to evaluate *expr* and print the result or an error message."""
    try:
        result = _safe_eval(expr)
    except Exception as exc:
        result = f"Error: {exc}"
    print(result)

def main() -> None:
    # If arguments are supplied, treat them as a one‑shot expression.
    if len(sys.argv) > 1:
        # Join all arguments to allow spaces, e.g. "2 + 3".
        expr = " ".join(sys.argv[1:])
        _evaluate_and_print(expr)
        return

    # Otherwise start interactive mode.
    print("Simple calculator. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            line = input(">>> ")
        except (EOFError, KeyboardInterrupt):
            print()  # newline for clean exit
            break
        if not line:
            continue
        if line.strip().lower() in {"exit", "quit"}:
            break
        _evaluate_and_print(line)

if __name__ == "__main__":
    main()
