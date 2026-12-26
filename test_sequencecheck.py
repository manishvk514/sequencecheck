import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from sequencecheck import audit, main


class SequenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, *names):
        for name in names:
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'x')

    def run_cli(self, *options):
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = main([str(self.root), '--json', *options])
        return code, json.loads(stream.getvalue())

    def test_edges(self):
        self.put('cam2.v01.1002.exr', 'cam2.v01.1004.exr')
        code, data = self.run_cli('--start', '1001', '--end', '1006')
        self.assertEqual(code, 1)
        self.assertEqual(data['sequences'][0]['issues']['missing'],
                         [[1001, 1001], [1003, 1003], [1005, 1006]])

    def test_collision(self):
        self.put('a_01.exr', 'a_001.EXR')
        issues = audit(self.root)[0]['issues']
        self.assertEqual(len(issues['duplicates']['1']), 2)
        self.assertEqual(issues['padding'], ['a_001.EXR'])

    def test_extreme_range(self):
        self.put('0.dpx', '999999999999.dpx')
        self.assertEqual(audit(self.root)[0]['missing_count'], 999999999998)

    def test_rollover(self):
        self.put('shot.9999.png', 'shot.10000.png')
        self.assertEqual(self.run_cli()[0], 0)

    def test_recursive(self):
        self.put('left/a1.exr', 'right/a4.exr', 'notes.txt')
        self.assertEqual(self.run_cli()[0], 2)
        self.assertEqual(len(audit(self.root, recursive=True)), 2)

    def test_zero_size(self):
        (self.root / 'a.001.tif').touch()
        self.assertEqual(audit(self.root)[0]['issues']['empty'], ['a.001.tif'])

    def test_filter(self):
        self.put('a1.png', 'b2.png', 'a1.exr')
        self.assertEqual(len(audit(self.root, prefix='a')), 2)

    def test_outside(self):
        self.put('a1.png', 'a2.png')
        self.assertEqual(audit(self.root, start=2)[0]['issues']['outside'], [1])

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            audit(self.root, 4, 1)

    def test_unpadded(self):
        self.put('render9.png', 'render10.png')
        self.assertTrue(audit(self.root)[0]['ok'])

    def test_ignore_incomplete_proxies(self):
        self.put('a1.EXR', 'a2.exr', 'a1.jpg', 'a3.jpg')
        self.assertEqual(self.run_cli()[0], 1)
        self.assertEqual(self.run_cli('--ext', '.ExR')[0], 0)

    def test_two_formats(self):
        self.put('a1.dpx', 'a1.png', 'a1.jpg')
        _, report = self.run_cli('--ext', 'DPX', '--ext', 'png')
        self.assertEqual([r['extension'] for r in report['sequences']], ['dpx', 'png'])

    def test_no_matches(self):
        self.put('a1.exr')
        self.assertEqual(self.run_cli('--ext', 'png')[0], 2)

    def test_invalid_extension(self):
        with self.assertRaises(ValueError):
            audit(self.root, extensions=['mov'])
