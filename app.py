# app.py
# Simple Calculator Streamlit app
# Ready to upload to GitHub and deploy on share.stream.io (Streamlit Cloud)
# Only standard library + streamlit required.

import ast
import operator as op
import math
import io
import csv
from typing import Any

import streamlit as st

# -------------------------
# Safe expression evaluator
# -------------------------
# Allowed operators mapping
ALLOWED_OPERATORS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
    ast.FloorDiv: op.floordiv,
}

# Allowed functions (math)
ALLOWED_FUNCTIONS = {
    "sqrt": math.sqrt,
    "round": round,
    "abs": abs,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "factorial": math.factorial,
    "ceil": math.ceil,
    "floor": math.floor,
    "exp": math.exp,
    "pow": pow,
    "pi": math.pi,
    "e": math.e,
}


def eval_expr(node: ast.AST) -> Any:
    """
    Recursively evaluate an AST node containing a numeric expression
    using only allowed nodes/operators/functions.
    """
    if isinstance(node, ast.Expression):
        return eval_expr(node.body)

    if isinstance(node, ast.Num):  # < Py3.8: ast.Num
        return node.n

    if hasattr(ast, "Constant") and isinstance(node, ast.Constant):  # Py3.8+: ast.Constant
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numeric constants are allowed.")

    if isinstance(node, ast.BinOp):
        left = eval_expr(node.left)
        right = eval_expr(node.right)
        op_type = type(node.op)
        if op_type in ALLOWED_OPERATORS:
            try:
                return ALLOWED_OPERATORS[op_type](left, right)
            except ZeroDivisionError:
                raise ZeroDivisionError("Division by zero.")
        raise ValueError(f"Operator {op_type} not allowed.")

    if isinstance(node, ast.UnaryOp):
        operand = eval_expr(node.operand)
        op_type = type(node.op)
        if op_type in ALLOWED_OPERATORS:
            return ALLOWED_OPERATORS[op_type](operand)
        raise ValueError(f"Unary operator {op_type} not allowed.")

    if isinstance(node, ast.Call):
        # only allow simple names like sqrt(4), round(2.345, 2)
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name in ALLOWED_FUNCTIONS:
                func = ALLOWED_FUNCTIONS[func_name]
                args = [eval_expr(a) for a in node.args]
                # do not support keywords
                return func(*args)
        raise ValueError("Function calls are restricted.")

    if isinstance(node, ast.Name):
        # allow mathematical constants like pi, e
        if node.id in ALLOWED_FUNCTIONS:
            val = ALLOWED_FUNCTIONS[node.id]
            if isinstance(val, (int, float)):
                return val
        raise ValueError(f"Name {node.id} not allowed.")

    raise ValueError(f"Unsupported expression: {ast.dump(node)}")


def safe_eval(expr: str) -> float:
    """
    Parse and evaluate a user expression safely.
    Accepts e.g. "2+3*sqrt(16)/4 - 1.5**2"
    """
    try:
        parsed = ast.parse(expr, mode="eval")
        return eval_expr(parsed)
    except ZeroDivisionError:
        raise
    except Exception as e:
        raise ValueError(f"Invalid expression: {e}")


# -------------------------
# Streamlit UI and logic
# -------------------------
st.set_page_config(page_title="Simple Calculator", page_icon="🧮", layout="centered")

st.title("🧮 Simple Calculator")
st.caption("A small, safe calculator app — upload this `app.py` to GitHub and deploy on share.stream.io")

# Initialize session state for history and memory
if "history" not in st.session_state:
    st.session_state.history = []  # list of tuples: (expression, result, error_flag)
if "memory" not in st.session_state:
    st.session_state.memory = 0.0

# Sidebar: quick reference
with st.sidebar:
    st.header("Quick Reference")
    st.markdown(
        """
- You can type expressions (e.g. `2+3*4`, `sqrt(16)`, `round(2.345,2)`, `pi * 2**2`).
- Supported functions: `sqrt`, `round`, `abs`, `log`, `log10`, `sin`, `cos`, `tan`, `factorial`, `ceil`, `floor`, `exp`, `pow`
- Constants: `pi`, `e`
- Operators: `+ - * / % // **`
"""
    )
    st.divider()
    st.write("Memory:")
    st.write(f"Current memory value: **{st.session_state.memory}**")
    if st.button("Clear memory"):
        st.session_state.memory = 0.0
        st.success("Memory cleared")


# Main input area
st.header("Enter expression")
expr = st.text_input(
    "Expression",
    value="",
    placeholder="e.g. 12/4 + 3*sqrt(9) - round(2.345,2)",
    key="expr_input",
)

col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    compute = st.button("Compute")
with col2:
    add_mem = st.button("M+ (Add result to memory)")
with col3:
    sub_mem = st.button("M- (Subtract result from memory)")

# Evaluate when compute clicked
result = None
error_msg = None
if compute:
    if expr.strip() == "":
        error_msg = "Please enter an expression."
    else:
        try:
            result = safe_eval(expr)
            st.success(f"Result: {result}")
            st.session_state.history.insert(0, (expr, result, False))
        except ZeroDivisionError:
            error_msg = "Error: Division by zero."
            st.error(error_msg)
            st.session_state.history.insert(0, (expr, None, True))
        except Exception as e:
            error_msg = f"Invalid expression: {e}"
            st.error(error_msg)
            st.session_state.history.insert(0, (expr, None, True))

# Memory operations depend on last computed result
last_valid = None
for rec in st.session_state.history:
    if not rec[2]:
        last_valid = rec[1]
        break

if add_mem:
    if last_valid is None:
        st.warning("No valid result in history to add to memory.")
    else:
        st.session_state.memory += last_valid
        st.success(f"Added {last_valid} to memory. New memory: {st.session_state.memory}")

if sub_mem:
    if last_valid is None:
        st.warning("No valid result in history to subtract from memory.")
    else:
        st.session_state.memory -= last_valid
        st.success(f"Subtracted {last_valid} from memory. New memory: {st.session_state.memory}")

# Quick buttons for inserting operators / functions
st.markdown("### Quick buttons")
ops_col1, ops_col2, ops_col3, ops_col4 = st.columns(4)
if ops_col1.button("+"):
    st.session_state.expr_input = st.session_state.expr_input + "+"
if ops_col1.button("-"):
    st.session_state.expr_input = st.session_state.expr_input + "-"
if ops_col1.button("*"):
    st.session_state.expr_input = st.session_state.expr_input + "*"
if ops_col1.button("/"):
    st.session_state.expr_input = st.session_state.expr_input + "/"

if ops_col2.button("sqrt()"):
    st.session_state.expr_input = st.session_state.expr_input + "sqrt()"
if ops_col2.button("pi"):
    st.session_state.expr_input = st.session_state.expr_input + "pi"
if ops_col2.button("e"):
    st.session_state.expr_input = st.session_state.expr_input + "e"
if ops_col2.button("**"):
    st.session_state.expr_input = st.session_state.expr_input + "**"

if ops_col3.button("round(,2)"):
    st.session_state.expr_input = st.session_state.expr_input + "round(,2)"
if ops_col3.button("abs()"):
    st.session_state.expr_input = st.session_state.expr_input + "abs()"
if ops_col3.button("%"):
    st.session_state.expr_input = st.session_state.expr_input + "%"
if ops_col3.button("//"):
    st.session_state.expr_input = st.session_state.expr_input + "//"

if ops_col4.button("Clear input"):
    st.session_state.expr_input = ""
if ops_col4.button("Use memory"):
    st.session_state.expr_input = st.session_state.expr_input + str(st.session_state.memory)

# History display and utilities
st.header("History")
if len(st.session_state.history) == 0:
    st.info("No calculations yet.")
else:
    # show first 12 entries
    for i, (e, r, err) in enumerate(st.session_state.history[:12]):
        if err:
            st.markdown(f"- ❗ `{e}` → **Error**")
        else:
            st.markdown(f"- `{e}` → **{r}**")
    st.divider()
    cold1, cold2, cold3 = st.columns([1, 1, 1])
    with cold1:
        if st.button("Clear history"):
            st.session_state.history = []
            st.success("History cleared")
    with cold2:
        # prepare CSV for download
        csv_buffer = io.StringIO()
        writer = csv.writer(csv_buffer)
        writer.writerow(["expression", "result", "error"])
        for (e, r, err) in st.session_state.history:
            writer.writerow([e, "" if r is None else r, err])
        st.download_button("Download history (CSV)", data=csv_buffer.getvalue(), file_name="calculator_history.csv", mime="text/csv")
    with cold3:
        if st.button("Paste last result into input"):
            if last_valid is None:
                st.warning("No valid result to paste.")
            else:
                st.session_state.expr_input = st.session_state.expr_input + str(last_valid)

# Extra utilities
st.markdown("---")
st.subheader("Utilities")
util_col1, util_col2 = st.columns(2)

with util_col1:
    if st.button("Evaluate sample expressions"):
        samples = [
            "2 + 3 * 4",
            "sqrt(16) + round(2.345,2)",
            "pi * 2**2",
            "factorial(5)",
            "100 // 7",
            "10 % 3",
        ]
        results = []
        for s in samples:
            try:
                results.append((s, safe_eval(s), False))
            except Exception:
                results.append((s, None, True))
        # prepend to history
        for rec in reversed(results):
            st.session_state.history.insert(0, rec)
        st.experimental_rerun()

with util_col2:
    if st.button("Show last 5 expressions as code block"):
        code_block = "\n".join([f"{i+1}. {e} → {('Error' if err else r)}" for i, (e, r, err) in enumerate(st.session_state.history[:5])])
        st.code(code_block)

st.markdown("---")
st.caption("This app uses a safe expression parser (AST) to avoid arbitrary code execution. Only math operations and allowed functions/constants are supported.")

# Footer: instructions for GitHub / Streamlit Cloud deployment (kept minimal)
st.markdown(
    """
**Deploy notes (for GitHub / share.stream.io)**

1. Create a GitHub repo and add this file as `app.py`.
2. Add `streamlit` to `requirements.txt` (e.g. `streamlit>=1.0`).
3. On Streamlit Cloud (share.stream.io), connect the repo and deploy — it will detect `app.py` automatically.

"""
)
