import json
import runpy
import tempfile
import unittest
from pathlib import Path

validate = runpy.run_path(str(Path(__file__).with_name('plan_gate.py')))['validate']


class Planning(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'brief.md').write_text('negative duration')
        self.write('A', 'alpha')
        self.write('B', 'beta')

    def write(self, name, who, **extra):
        data = dict(vendor=who, model=who+'-1', context=who+'-session', text=name)
        data.update(extra)
        (self.root / (name+'.json')).write_text(json.dumps(data))

    def gate(self, step, expected=None):
        return validate(self.root, step, expected)

    def rejected(self, step):
        with self.assertRaises((ValueError, OSError)):
            self.gate(step)

    def cross(self, major=False):
        pair = self.gate('pair')
        self.write('A-on-B', 'alpha', major=False, pair=pair)
        self.write('B-on-A', 'beta', major=major, pair=pair)
        cross, action = self.gate('cross').split()
        self.assertEqual(action, 'blind' if major else 'decide')
        self.write('decision', 'host', cross=cross, resolved=True,
                   disposition='keep boundary', plan='reject negatives', checks='test zero')
        return cross

    def test_resume(self):
        self.cross()
        final = self.gate('decide')
        self.assertEqual(self.gate('verify', final), final)
        with self.assertRaises(ValueError):
            self.gate('verify', 'stale')
        (self.root / 'brief.md').write_text('new scope')
        self.rejected('decide')

    def test_independence(self):
        for key in ('vendor', 'context', 'model', 'text'):
            a = json.loads((self.root/'A.json').read_text())
            self.write('B', 'beta', **{key: a[key]})
            self.rejected('pair')

    def test_no_shortcuts(self):
        self.rejected('decide')
        pair = self.gate('pair')
        self.write('A-on-B', 'alpha', major=False, pair=pair)
        self.rejected('cross')
        self.write('B-on-A', 'alpha', major=False, pair=pair)
        self.rejected('cross')
        self.write('B-on-A', 'beta', major=False, pair='old')
        self.rejected('cross')
        self.write('B-on-A', 'beta', major='false', pair=pair)
        self.rejected('cross')

    def test_blind_before_verdict(self):
        self.cross(True)
        self.rejected('decide')
        self.write('C', 'alpha')
        self.rejected('blind')
        self.write('C', 'gamma')
        self.rejected('decide')
        blind = self.gate('blind')
        self.rejected('decide')
        self.write('verdict', 'gamma', blind=blind)
        self.gate('decide')
        self.write('C', 'gamma', text='replacement')
        self.rejected('decide')

    def test_unresolved(self):
        cross = self.cross()
        self.write('decision', 'host', cross=cross, resolved=False,
                   disposition='pending', plan='test', checks='unit')
        self.rejected('decide')


if __name__ == '__main__':
    unittest.main()
