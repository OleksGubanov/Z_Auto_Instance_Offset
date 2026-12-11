import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / 'z_aio' / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


p = load('presets')
c = load('core')


class Tests(unittest.TestCase):
    def test_presets(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / 'config' / 'presets.json'
            store = p.PresetStore(file)
            s = SimpleNamespace(preset_id=p.DEFAULT_ID)
            p.apply_values(s, p.DEFAULT)
            self.assertTrue(store.matches(s))
            s.z = 'MAX'
            self.assertFalse(store.matches(s))
            k = store.add('Roof', p.settings_tuple(s))
            s.preset_id = k
            self.assertTrue(store.matches(s))
            self.assertRaises(ValueError, store.add, 'roof', p.DEFAULT)
            self.assertRaises(ValueError, store.add, ' ', p.DEFAULT)
            store.rename(k, 'Roof 3D')
            self.assertEqual(store.get(k)['name'], 'Roof 3D')
            store.update(k, p.DEFAULT)
            self.assertFalse(store.matches(s))
            s.z = 'ZERO'
            self.assertTrue(store.matches(s))
            loaded = p.PresetStore(file)
            self.assertEqual(loaded.items, store.items)
            loaded.remove(k)
            loaded.remove(p.DEFAULT_ID)
            self.assertEqual(p.PresetStore(file).items, [])

    def test_bad_file_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / 'presets.json'
            file.write_text('invalid json')
            store = p.PresetStore(file)
            self.assertTrue(store.error)
            self.assertRaises(ValueError, store.add, 'New', p.DEFAULT)
            self.assertEqual(file.read_text(), 'invalid json')

    def test_calculation_regression(self):
        self.assertEqual(c.calculate([(1, 2, 3), (4, 5, 6)], p.DEFAULT[1:]), (1, 2, 0))
        self.assertEqual(c.calculate([(1, 2, 3), (4, 5, 6)], p.DEFAULT[1:], True), (2.5, 3.5, 4.5))
        self.assertIsNone(c.calculate([], p.DEFAULT[1:]))
        self.assertEqual(c.calculate([(1, 9, 2), (4, 2, 5)], ('MIN','MAX','MIN')), (1,9,2))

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


if __name__ == '__main__':
    unittest.main()
