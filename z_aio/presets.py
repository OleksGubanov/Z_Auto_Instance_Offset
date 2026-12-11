"""Validated local storage for presets and current add-on settings."""
import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path
from threading import RLock
from uuid import uuid4

AXIS_VALUES = ("MIN", "MAX", "AVERAGE", "ZERO")
SOURCE_VALUES = ("OBJECTS", "COLLECTIONS", "ALL")
DEFAULT_ID = "near_2d"
DEFAULT = ("MIN", "MIN", "ZERO")
AVERAGE = ("AVERAGE",) * 3
MAX_BYTES = 1024 * 1024


def default_presets():
    return [
        {"id": DEFAULT_ID, "name": "Near 2D", "values": list(DEFAULT)},
        {"id": "average", "name": "Average", "values": list(AVERAGE)},
    ]


def default_data():
    return {
        "version": 2,
        "presets": default_presets(),
        "state": {"preset_id": DEFAULT_ID, "values": list(DEFAULT), "source": "OBJECTS"},
    }


def read_json(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Settings file exceeds the size limit")
    return json.loads(raw.decode("utf-8"))


def valid_values(values):
    return (
        isinstance(values, list)
        and len(values) == 3
        and all(isinstance(v, str) and v in AXIS_VALUES for v in values)
    )


def validate(data):
    if not isinstance(data, dict) or data.get("version") != 2:
        raise ValueError("Unsupported settings format")
    items = data.get("presets")
    if not isinstance(items, list):
        raise ValueError("Invalid preset list")
    ids, names = set(), set()
    for p in items:
        if not isinstance(p, dict):
            raise ValueError("Invalid preset")
        name, key, values = p.get("name"), p.get("id"), p.get("values")
        if (
            not isinstance(name, str) or not name.strip()
            or not isinstance(key, str) or not key or key in ids
            or name.casefold() in names or not valid_values(values)
        ):
            raise ValueError("Invalid or duplicate preset")
        ids.add(key)
        names.add(name.casefold())
    state = data.get("state")
    if (
        not isinstance(state, dict)
        or not valid_values(state.get("values"))
        or state.get("source") not in SOURCE_VALUES
        or not isinstance(state.get("preset_id"), str)
        or (state["preset_id"] and state["preset_id"] not in ids)
    ):
        raise ValueError("Invalid current settings")
    return data


def migrate_v1(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Unsupported legacy preset format")
    old = data.get("presets")
    if not isinstance(old, list):
        raise ValueError("Invalid legacy preset list")
    items = []
    for p in old:
        if not isinstance(p, dict):
            raise ValueError("Invalid legacy preset")
        values = p.get("values")
        if (
            not isinstance(values, list) or len(values) != 4
            or values[0] not in ("MANUAL", "AVERAGE")
            or not valid_values(values[1:])
        ):
            raise ValueError("Invalid legacy preset values")
        items.append({
            "id": p.get("id"), "name": p.get("name"),
            "values": list(AVERAGE if values[0] == "AVERAGE" else values[1:]),
        })
    result = default_data()
    result["presets"] = items
    result["state"]["preset_id"] = ""
    validate(result)
    # Preserve user presets, including renamed or edited defaults.
    for builtin in default_presets():
        if any(p["id"] == builtin["id"] for p in items):
            continue
        used = {p["name"].casefold() for p in items}
        if builtin["name"].casefold() in used:
            stem = builtin["name"] + " (Default)"
            builtin["name"] = stem
            n = 2
            while builtin["name"].casefold() in used:
                builtin["name"] = f"{stem} {n}"
                n += 1
        items.append(builtin)
    near = next(p for p in items if p["id"] == DEFAULT_ID)
    result["state"]["preset_id"] = near["id"]
    result["state"]["values"] = list(near["values"])
    return validate(result)


class PresetStore:
    def __init__(self, path, legacy_path=None):
        self.path = Path(path) if path is not None else None
        self._lock = RLock()
        self.data = default_data()
        self.load_error = ""
        self.write_error = ""
        if self.path is None:
            self.load_error = "User settings directory is unavailable"
            return
        try:
            try:
                self.data = validate(read_json(self.path))
            except FileNotFoundError:
                if legacy_path is None:
                    return
                try:
                    migrated = migrate_v1(read_json(Path(legacy_path)))
                except FileNotFoundError:
                    return
                self.data = migrated
                try:
                    self._commit(migrated, force=True)
                except (OSError, ValueError):
                    # Keep the original file intact; a later edit can retry.
                    pass
        except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
            self.load_error = f"Cannot read settings: {exc}"

    @property
    def error(self):
        return self.load_error or self.write_error

    @property
    def items(self):
        return self.data["presets"]

    @property
    def selected_id(self):
        return self.data["state"]["preset_id"]

    @property
    def values(self):
        return tuple(self.data["state"]["values"])

    @property
    def source(self):
        return self.data["state"]["source"]

    def get(self, key):
        return next((p for p in self.items if p["id"] == key), None)

    def matches(self):
        p = self.get(self.selected_id)
        return bool(p and tuple(p["values"]) == self.values)

    def label(self):
        p = self.get(self.selected_id)
        return p["name"] + ("" if self.matches() else "*") if p else "Custom*"

    def _commit(self, data, force=False):
        if self.load_error:
            raise ValueError(self.load_error)
        if not force and data == self.data and not self.write_error:
            return
        temp = None
        try:
            validate(data)
            encoded = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            if len(encoded) > MAX_BYTES:
                raise ValueError("Settings file exceeds the size limit")
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=self.path.parent, delete=False
            ) as stream:
                temp = stream.name
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
        except (OSError, ValueError) as exc:
            self.write_error = f"Cannot save settings: {exc}"
            raise
        finally:
            if temp is not None:
                try:
                    os.unlink(temp)
                except OSError:
                    pass
        self.data = data
        self.write_error = ""

    def _name(self, name, exclude=None):
        name = name.strip()
        if not name:
            raise ValueError("Preset name cannot be empty")
        if any(p["name"].casefold() == name.casefold() and p["id"] != exclude
               for p in self.items):
            raise ValueError("A preset with this name already exists")
        return name

    def next_name(self):
        used = {p["name"].casefold() for p in self.items}
        name, i = "Preset", 1
        while name.casefold() in used:
            i += 1
            name = f"Preset {i}"
        return name

    def set_axis(self, axis, value):
        if axis not in (0, 1, 2) or value not in AXIS_VALUES:
            raise ValueError("Invalid axis setting")
        with self._lock:
            data = deepcopy(self.data)
            data["state"]["values"][axis] = value
            self._commit(data)

    def set_source(self, value):
        if value not in SOURCE_VALUES:
            raise ValueError("Invalid collection source")
        with self._lock:
            data = deepcopy(self.data)
            data["state"]["source"] = value
            self._commit(data)

    def select(self, key):
        with self._lock:
            p = self.get(key)
            if not p:
                raise ValueError("Preset not found")
            data = deepcopy(self.data)
            data["state"].update(preset_id=key, values=list(p["values"]))
            self._commit(data)

    def add(self, name):
        with self._lock:
            key = uuid4().hex
            data = deepcopy(self.data)
            data["presets"].append({
                "id": key, "name": self._name(name), "values": list(self.values),
            })
            data["state"]["preset_id"] = key
            self._commit(data)
            return key

    def update(self, key):
        with self._lock:
            if not self.get(key):
                raise ValueError("Preset not found")
            data = deepcopy(self.data)
            next(p for p in data["presets"] if p["id"] == key)["values"] = list(self.values)
            self._commit(data)

    def rename(self, key, name):
        with self._lock:
            if not self.get(key):
                raise ValueError("Preset not found")
            name = self._name(name, key)
            data = deepcopy(self.data)
            next(p for p in data["presets"] if p["id"] == key)["name"] = name
            self._commit(data)

    def remove(self, key):
        with self._lock:
            if not self.get(key):
                raise ValueError("Preset not found")
            data = deepcopy(self.data)
            data["presets"] = [p for p in data["presets"] if p["id"] != key]
            if data["state"]["preset_id"] == key:
                data["state"]["preset_id"] = ""
            self._commit(data)
