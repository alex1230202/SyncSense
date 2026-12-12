import csv
import itertools
import unittest
from pathlib import Path

import numpy as np
import radio as r


class RadioTests(unittest.TestCase):
    def test_all_labels(self):
        bits = np.array(list(itertools.product((0,1),repeat=4)))
        np.testing.assert_equal(r.demod(r.mod(bits)),bits)
        self.assertAlmostEqual(np.mean(abs(r.mod(bits))**2),1)

    def test_noiseless(self):
        xy = np.array([21.4,14.1])
        for bw in [10,20,40]:
            t,e,_,evm = r.receive(5,xy,bw,snr=np.inf)
            self.assertEqual(e,0)
            self.assertLess(evm,1e-12)
            np.testing.assert_allclose(r.locate(t),xy,atol=.002)

    def test_tdoa_common_epoch(self):
        xy = [50.,45.]
        t = np.linalg.norm(r.RX-xy,axis=1)/r.C
        for robust in (False,True):
            np.testing.assert_allclose(r.locate(t+.012,robust),xy,atol=1e-6)

    def test_prefix(self):
        with self.assertRaises(ValueError):
            r.receive(7,[6,5],300)

    def test_single_path_ambiguity(self):
        clean = r.receive(8,[18,33],20,snr=np.inf)[0]
        late = r.receive(8,[18,33],20,'nlos',snr=np.inf)[0]
        clean[1] += 45e-9
        np.testing.assert_allclose(clean,late,atol=1e-11,rtol=0)

    def test_paired_export(self):
        with Path('results/trials.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),4320)
        for i in range(0,len(rows),12):
            a,b = rows[i],rows[i+4]
            self.assertEqual(a['bit_errors'],b['bit_errors'])
            self.assertEqual(a['evm'],b['evm'])
            self.assertAlmostEqual(float(b['rx1_ns'])-float(a['rx1_ns']),50)
            for j in [0,2,3,4,5]:
                self.assertEqual(a[f'rx{j}_ns'],b[f'rx{j}_ns'])

    def test_metrics(self):
        with Path('results/trials.csv').open() as f:
            rows = list(csv.DictReader(f))
        with Path('results/summary.csv').open() as f:
            for s in csv.DictReader(f):
                subset = [a for a in rows if all(a[k]==s[k] for k in ('mhz','scene','solver'))]
                errors = sorted(np.hypot(float(a['x'])-float(a['xhat']),
                                         float(a['y'])-float(a['yhat'])) for a in subset)
                self.assertEqual(len(errors),120)
                self.assertAlmostEqual(.95*errors[113]+.05*errors[114],float(s['p95']))
