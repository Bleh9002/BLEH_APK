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


_UNIT_GROUPS = {
    "length": {"m": 1.0, "km": 1000.0, "cm": 0.01, "mm": 0.001,
               "mi": 1609.344, "ft": 0.3048, "in": 0.0254, "yd": 0.9144},
    "mass": {"kg": 1.0, "g": 0.001, "mg": 0.000001, "lb": 0.45359237,
             "oz": 0.028349523125, "tonne": 1000.0},
    "volume": {"l": 1.0, "ml": 0.001, "m3": 1000.0,
               "cup": 0.2365882365, "pt": 0.473176473, "qt": 0.946352946,
               "gal": 3.785411784},
    "time": {"s": 1.0, "sec": 1.0, "min": 60.0, "h": 3600.0,
             "hr": 3600.0, "day": 86400.0, "week": 604800.0},
}
_UNIT_ALIASES = {
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "mile": "mi", "miles": "mi", "foot": "ft", "feet": "ft", "inch": "in", "inches": "in",
    "yard": "yd", "yards": "yd", "kilogram": "kg", "kilograms": "kg",
    "gram": "g", "grams": "g", "milligram": "mg", "milligrams": "mg",
    "pound": "lb", "pounds": "lb", "ounce": "oz", "ounces": "oz",
    "liter": "l", "liters": "l", "litre": "l", "litres": "l",
    "milliliter": "ml", "milliliters": "ml", "millilitre": "ml", "millilitres": "ml",
    "gallon": "gal", "gallons": "gal", "second": "s", "seconds": "s",
    "minute": "min", "minutes": "min", "hour": "h", "hours": "h",
    "hours": "h", "days": "day", "weeks": "week",
    "celsius": "c", "centigrade": "c", "fahrenheit": "f", "kelvin": "k",
}


def convert_units(value, from_unit, to_unit):
    if type(value) not in (int, float) or not math.isfinite(float(value)) or abs(value) > 1e100:
        return "Give me a finite numeric value to convert."
    if not isinstance(from_unit, str) or not isinstance(to_unit, str):
        return "Give me both source and target units."
    source = _UNIT_ALIASES.get(from_unit.strip().lower(), from_unit.strip().lower())
    target = _UNIT_ALIASES.get(to_unit.strip().lower(), to_unit.strip().lower())
    if source in ("c", "f", "k") or target in ("c", "f", "k"):
        if source not in ("c", "f", "k") or target not in ("c", "f", "k"):
            return "Temperature can only be converted between Celsius, Fahrenheit and Kelvin."
        celsius = float(value) if source == "c" else ((float(value) - 32) * 5 / 9 if source == "f" else float(value) - 273.15)
        result = celsius if target == "c" else (celsius * 9 / 5 + 32 if target == "f" else celsius + 273.15)
        labels = {"c": "°C", "f": "°F", "k": "K"}
        return f"{value:g} {labels[source]} = {result:.8g} {labels[target]}"
    for group, units in _UNIT_GROUPS.items():
        if source in units and target in units:
            result = float(value) * units[source] / units[target]
            return f"{value:g} {source} = {result:.8g} {target}"
    return "I don't support that unit pair yet. Try compatible length, mass, volume, time or temperature units."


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
