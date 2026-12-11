import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def load(name):
    path = Path(__file__).parent / "z_aio" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p = load("presets")
c = load("core")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data" / "state.json"

    def test_defaults(self):
        s = p.PresetStore(self.path)
        self.assertEqual(s.values, p.DEFAULT)
        self.assertEqual(s.label(), "Near 2D")
        self.assertEqual(s.get("average")["values"], list(p.AVERAGE))

    def test_restart_and_unsaved_settings(self):
        s = p.PresetStore(self.path)
        s.select("average")
        s.set_axis(2, "ZERO")
        s.set_source("COLLECTIONS")
        self.assertEqual(s.label(), "Average*")
        reopened = p.PresetStore(self.path)
        self.assertEqual(reopened.selected_id, "average")
        self.assertEqual(reopened.values, ("AVERAGE", "AVERAGE", "ZERO"))
        self.assertEqual(reopened.source, "COLLECTIONS")
        self.assertEqual(reopened.label(), "Average*")
        self.assertEqual(reopened.get("average")["values"], list(p.AVERAGE))

    def test_crud_and_restart(self):
        s = p.PresetStore(self.path)
        s.set_axis(2, "MAX")
        key = s.add("Roof")
        self.assertEqual(s.label(), "Roof")
        self.assertRaises(ValueError, s.add, "roof")
        self.assertRaises(ValueError, s.add, " ")
        s.rename(key, "Roof 3D")
        s.set_axis(2, "ZERO")
        s.update(key)
        s.set_source("ALL")
        s = p.PresetStore(self.path)
        self.assertEqual(s.label(), "Roof 3D")
        self.assertEqual(s.get(key)["values"], list(p.DEFAULT))
        self.assertEqual(s.source, "ALL")
        s.remove(key)
        s.remove("average")
        s.remove(p.DEFAULT_ID)
        s = p.PresetStore(self.path)
        self.assertEqual(s.items, [])
        self.assertEqual(s.label(), "Custom*")
        self.assertEqual(s.values, p.DEFAULT)

    def test_source_is_independent_of_preset(self):
        s = p.PresetStore(self.path)
        s.set_source("ALL")
        s.select("average")
        self.assertEqual(s.source, "ALL")
        self.assertEqual(s.values, p.AVERAGE)
        s.select(p.DEFAULT_ID)
        self.assertEqual(s.source, "ALL")

    def test_v1_migration_preserves_original(self):
        legacy = Path(self.tmp.name) / "presets.json"
        raw = json.dumps({"version": 1, "presets": [
            {"id": "roof", "name": "Roof", "values": ["MANUAL", "MAX", "MIN", "ZERO"]},
            {"id": "mean", "name": "My Average", "values": ["AVERAGE", "MIN", "MIN", "ZERO"]},
        ]})
        legacy.write_text(raw, encoding="utf-8")
        s = p.PresetStore(self.path, legacy)
        self.assertEqual(s.get("roof")["values"], ["MAX", "MIN", "ZERO"])
        self.assertEqual(s.get("mean")["values"], list(p.AVERAGE))
        self.assertEqual(s.get(p.DEFAULT_ID)["name"], "Near 2D")
        self.assertEqual(s.get("average")["name"], "Average")
        self.assertTrue(self.path.exists())
        self.assertEqual(legacy.read_text(encoding="utf-8"), raw)
        s.set_axis(2, "MAX")
        self.assertEqual(p.PresetStore(self.path, legacy).values, ("MIN", "MIN", "MAX"))

    def test_migration_name_collision(self):
        legacy = Path(self.tmp.name) / "presets.json"
        legacy.write_text(json.dumps({"version": 1, "presets": [
            {"id": "custom", "name": "Average", "values": ["MANUAL", "MIN", "MIN", "ZERO"]},
        ]}), encoding="utf-8")
        s = p.PresetStore(self.path, legacy)
        self.assertEqual(s.get("custom")["name"], "Average")
        self.assertEqual(s.get("average")["name"], "Average (Default)")
        self.assertEqual(s.get("average")["values"], list(p.AVERAGE))

    def test_bad_file_is_not_overwritten(self):
        self.path.parent.mkdir()
        for raw in ("invalid json", '{"version":99}', '{"version":2,"presets":[]}'):
            self.path.write_text(raw, encoding="utf-8")
            s = p.PresetStore(self.path)
            self.assertTrue(s.load_error)
            self.assertRaises(ValueError, s.set_axis, 0, "MAX")
            self.assertEqual(self.path.read_text(encoding="utf-8"), raw)

    def test_failed_atomic_write_keeps_previous_state(self):
        s = p.PresetStore(self.path)
        s.set_axis(0, "MAX")
        old = self.path.read_bytes()
        with patch.object(p.os, "replace", side_effect=PermissionError("denied")):
            self.assertRaises(OSError, s.set_axis, 0, "ZERO")
        self.assertEqual(s.values[0], "MAX")
        self.assertTrue(s.write_error)
        self.assertEqual(self.path.read_bytes(), old)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        s.set_axis(0, "ZERO")
        self.assertFalse(s.error)
        self.assertEqual(p.PresetStore(self.path).values[0], "ZERO")

    def test_invalid_values(self):
        s = p.PresetStore(self.path)
        self.assertRaises(ValueError, s.set_axis, 0, "BAD")
        self.assertRaises(ValueError, s.set_source, "BAD")
        self.assertRaises(ValueError, s.select, "missing")
        self.assertEqual(s.values, p.DEFAULT)


class CalculationTests(unittest.TestCase):
    def test_calculation_regression(self):
        points = [(1, 2, 3), (4, 5, 6)]
        self.assertEqual(c.calculate(points, p.DEFAULT), (1, 2, 0))
        self.assertEqual(c.calculate(points, p.AVERAGE), (2.5, 3.5, 4.5))
        self.assertEqual(c.calculate(points, p.AVERAGE), c.calculate(points, p.DEFAULT, True))
        self.assertIsNone(c.calculate([], p.DEFAULT))
        self.assertEqual(c.calculate([(1, 9, 2), (4, 2, 5)], ("MIN", "MAX", "MIN")), (1, 9, 2))

    def test_hierarchy(self):
        class Node:
            def __init__(self, parent=None, children=()):
                self.parent = parent
                self.children = children
        a = Node()
        b = Node(parent=a)
        child = Node(parent=b)
        self.assertEqual(list(c.roots([a, b, child])), [a])
        self.assertEqual(list(c.roots([a, child])), [a])
        leaf = Node()
        parent = Node(children=[leaf])
        self.assertEqual(list(c.leaves([leaf, parent])), [leaf])


if __name__ == "__main__":
    unittest.main()
