"""Persistent, file-independent presets. No Blender dependency."""
import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4

DEFAULT_ID = 'near_2d'
DEFAULT = ('MANUAL', 'MIN', 'MIN', 'ZERO')
AXIS_VALUES = {'MIN', 'MAX', 'AVERAGE', 'ZERO'}


def settings_tuple(settings):
    return (settings.method, settings.x, settings.y, settings.z)


def apply_values(settings, values):
    settings.method, settings.x, settings.y, settings.z = values


class PresetStore:
    def __init__(self, path):
        self.path = Path(path)
        self.items = [{'id': DEFAULT_ID, 'name': 'Near 2D', 'values': list(DEFAULT)}]
        self.error = ''
        try:
            with self.path.open(encoding='utf-8') as stream:
                data = json.load(stream)
            if data['version'] != 1 or not isinstance(data['presets'], list):
                raise ValueError('Unsupported preset file format')
            ids, names = set(), set()
            for p in data['presets']:
                name, key, values = p['name'], p['id'], p['values']
                if (not isinstance(name, str) or not name.strip() or
                        not isinstance(key, str) or not key or key in ids or
                        name.casefold() in names or not isinstance(values, list) or
                        len(values) != 4 or values[0] not in ('MANUAL', 'AVERAGE') or
                        any(v not in AXIS_VALUES for v in values[1:])):
                    raise ValueError('Invalid or duplicate preset')
                ids.add(key)
                names.add(name.casefold())
            self.items = data['presets']
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error = 'Cannot read presets: ' + str(exc)

    def get(self, key):
        return next((p for p in self.items if p['id'] == key), None)

    def matches(self, settings):
        p = self.get(settings.preset_id)
        return bool(p and tuple(p['values']) == settings_tuple(settings))

    def _write(self, items):
        if self.error:
            raise ValueError(self.error)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                             dir=self.path.parent, delete=False) as stream:
                temp = stream.name
                json.dump({'version': 1, 'presets': items}, stream, indent=2, ensure_ascii=False)
                stream.write('\n')
            os.replace(temp, self.path)
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)
        self.items = items

    def _name(self, name, exclude=None):
        name = name.strip()
        if not name:
            raise ValueError('Preset name cannot be empty')
        if any(p['name'].casefold() == name.casefold() and p['id'] != exclude
               for p in self.items):
            raise ValueError('A preset with this name already exists')
        return name

    def next_name(self):
        used = {p['name'].casefold() for p in self.items}
        name, i = 'Preset', 1
        while name.casefold() in used:
            i += 1
            name = f'Preset {i}'
        return name

    def add(self, name, values):
        key = uuid4().hex
        self._write(self.items + [{'id': key, 'name': self._name(name), 'values': list(values)}])
        return key

    def rename(self, key, name):
        if not self.get(key):
            raise ValueError('Preset not found')
        name = self._name(name, key)
        self._write([dict(p, name=name) if p['id'] == key else p for p in self.items])

    def update(self, key, values):
        if not self.get(key):
            raise ValueError('Preset not found')
        self._write([dict(p, values=list(values)) if p['id'] == key else p for p in self.items])

    def remove(self, key):
        if not self.get(key):
            raise ValueError('Preset not found')
        self._write([p for p in self.items if p['id'] != key])
