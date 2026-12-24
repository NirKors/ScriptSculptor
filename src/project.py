"""
Saving and reading projects. A project is the list of actions and the values of their fields, as JSON.
"""
import json
import tkinter as tk


def fields_of(action):
    """
    Returns the action's settable fields by name.
    """
    return {name: value for name, value in vars(action).items() if isinstance(value, tk.Variable)}


def save(path, actions):
    data = []
    for action in actions:
        values = {}
        for name, variable in fields_of(action).items():
            try:
                values[name] = variable.get()
            except tk.TclError:  # an empty number field keeps its default when reopened
                pass
        data.append({"action": action.name, "fields": values})

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def load(path, known_actions):
    """
    Reads a project file.

    Returns:
        list: (action name, {field: value}) pairs.

    Raises:
        ValueError: If the file is not a ScriptSculptor project.
    """
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    try:
        actions = [(item["action"], dict(item["fields"])) for item in data]
    except (KeyError, TypeError):
        raise ValueError("This is not a ScriptSculptor project file.")

    for name, _ in actions:
        if name not in known_actions:
            raise ValueError(f"Unknown action: {name}")
    return actions
