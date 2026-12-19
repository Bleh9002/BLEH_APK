"""Safe, local-first utilities for BLEH AI: calculator, notes, tasks and date/time."""
import ast
import json
import math
import operator
import os
from datetime import datetime
from pathlib import Path

DATA_FILE = Path.home() / ".config" / "bleh" / "assistant_data.json"
MAX_NOTES = 300
MAX_TASKS = 300

_BINOPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS = {
    "abs": abs, "round": round, "sqrt": math.sqrt,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "log": math.log, "log10": math.log10, "ceil": math.ceil,
    "floor": math.floor, "min": min, "max": max,
}
_CONSTANTS = {"pi": math.pi, "e": math.e}


def _evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent is too large.")
        result = _BINOPS[type(node.op)](left, right)
        if isinstance(result, complex) or not math.isfinite(float(result)):
            raise ValueError("Result is outside the supported range.")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        if node.keywords or len(node.args) > 10:
            raise ValueError("Unsupported function arguments.")
        return _FUNCS[node.func.id](*[_evaluate(arg) for arg in node.args])
    raise ValueError("Only basic arithmetic and approved math functions are allowed.")


def calculate(expression):
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 240:
        return "Please provide a calculation under 240 characters."
    try:
        tree = ast.parse(expression, mode="eval")
        result = _evaluate(tree.body)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return f"{expression.strip()} = {result}"
    except ZeroDivisionError:
        return "That calculation divides by zero."
    except (ValueError, TypeError, OverflowError, SyntaxError) as exc:
        return "I couldn't calculate that safely: " + str(exc)[:180]


def current_datetime():
    now = datetime.now().astimezone()
    return now.strftime("Local date: %A, %d %B %Y. Local time: %H:%M:%S. Time zone: %Z (UTC%z).")


def _load():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"notes": [], "tasks": []}
        notes = data.get("notes", [])
        tasks = data.get("tasks", [])
        return {
            "notes": notes if isinstance(notes, list) else [],
            "tasks": tasks if isinstance(tasks, list) else [],
        }
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {"notes": [], "tasks": []}


def _save(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = DATA_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(temp, 0o600)
    os.replace(temp, DATA_FILE)
    os.chmod(DATA_FILE, 0o600)


def save_note(title, content):
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 100:
        return "A note needs a title between 1 and 100 characters."
    if not isinstance(content, str) or not content.strip() or len(content.strip()) > 3000:
        return "Note content must contain 1-3,000 characters."
    data = _load()
    notes = data["notes"]
    if len(notes) >= MAX_NOTES:
        return "Your notes are full. Review your existing notes before adding more."
    note_id = max([int(n.get("id", 0)) for n in notes if isinstance(n, dict)] + [0]) + 1
    note = {
        "id": note_id, "title": title.strip(), "content": content.strip(),
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    notes.append(note)
    try:
        _save(data)
        return f"Saved note #{note_id}: {note['title']}."
    except OSError as exc:
        return "I couldn't save that note: " + str(exc)[:160]


def list_notes():
    notes = _load()["notes"]
    if not notes:
        return "You don't have any saved notes yet."
    rows = []
    for note in notes[-40:]:
        if isinstance(note, dict):
            rows.append(f"#{note.get('id', '?')} — {str(note.get('title', 'Untitled'))[:100]}: {str(note.get('content', ''))[:180]}")
    return "Your saved notes:\n" + "\n".join(rows)


def search_notes(query):
    if not isinstance(query, str) or not query.strip():
        return "Tell me what to search for in your notes."
    q = query.strip().lower()
    matches = [n for n in _load()["notes"] if isinstance(n, dict) and
               (q in str(n.get("title", "")).lower() or q in str(n.get("content", "")).lower())]
    if not matches:
        return "I couldn't find a note matching that search."
    return "Matching notes:\n" + "\n".join(
        f"#{n.get('id', '?')} — {n.get('title', 'Untitled')}: {str(n.get('content', ''))[:500]}"
        for n in matches[-20:]
    )


def add_task(title):
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 240:
        return "A task must contain 1-240 characters."
    data = _load()
    tasks = data["tasks"]
    if len(tasks) >= MAX_TASKS:
        return "Your task list is full."
    task_id = max([int(t.get("id", 0)) for t in tasks if isinstance(t, dict)] + [0]) + 1
    tasks.append({"id": task_id, "title": title.strip(), "done": False,
                  "created_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    try:
        _save(data)
        return f"Added task #{task_id}: {title.strip()}."
    except OSError as exc:
        return "I couldn't save that task: " + str(exc)[:160]


def list_tasks():
    tasks = [t for t in _load()["tasks"] if isinstance(t, dict)]
    if not tasks:
        return "Your task list is empty."
    open_tasks = [t for t in tasks if not t.get("done")]
    done_tasks = [t for t in tasks if t.get("done")]
    lines = [f"Tasks: {len(open_tasks)} open, {len(done_tasks)} completed."]
    lines.extend(f"[{'x' if t.get('done') else ' '}] #{t.get('id', '?')} — {t.get('title', '')}" for t in tasks[-50:])
    return "\n".join(lines)


def complete_task(task_id):
    if type(task_id) is not int or task_id < 1:
        return "Give me a valid task number."
    data = _load()
    for task in data["tasks"]:
        if isinstance(task, dict) and task.get("id") == task_id:
            if task.get("done"):
                return f"Task #{task_id} is already completed."
            task["done"] = True
            task["completed_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
            try:
                _save(data)
                return f"Marked task #{task_id} complete."
            except OSError as exc:
                return "I couldn't update that task: " + str(exc)[:160]
    return f"I couldn't find task #{task_id}."
