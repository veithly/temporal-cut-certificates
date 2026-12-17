import itertools
import random
import unittest
from dataclasses import replace

from temporal_cut_certificates import TemporalNetwork


class TemporalCutTests(unittest.TestCase):
    def test_same_tick_does_not_cascade(self):
        g = TemporalNetwork(3, 1, [(0, 0, 1), (0, 1, 2)])
        self.assertEqual(g.minimum_cut(0, 2).value, 0)

    def test_later_tick_connects(self):
        g = TemporalNetwork(3, 2, [(0, 0, 1), (1, 1, 2)])
        p = g.minimum_cut(0, 2)
        self.assertTrue(g.verify(0, 2, p))
        self.assertEqual(p.value, 1)

    def test_parallel_events_retained(self):
        g = TemporalNetwork(2, 1, [(0, 0, 1)] * 6 + [(0, 1, 0)] * 2)
        self.assertEqual(g.minimum_cut(0, 1).value, 6)
        self.assertEqual(g.minimum_cut(1, 0).value, 2)

    def test_tampered_certificates(self):
        g = TemporalNetwork(3, 2, [(0, 0, 1), (1, 1, 2)])
        ans = g.minimum_cut(0, 2)
        self.assertFalse(g.verify(0, 2, replace(ans, value=0)))
        self.assertFalse(g.verify(0, 2, replace(ans, flow=())))
        self.assertFalse(g.verify(0, 2, replace(ans, flow=(0,) * len(ans.flow))))
        self.assertFalse(g.verify(0, 2, replace(ans, births=(0, 0, 0))))

    def test_huge_idle_span_is_not_materialized(self):
        T = 10**80
        g = TemporalNetwork(3, T, [(0, 0, 1), (T - 1, 1, 2)])
        self.assertEqual(g.minimum_cut(0, 2).value, 1)

    def test_input_boundary(self):
        with self.assertRaises(ValueError):
            TemporalNetwork(3, 0, [(0, 0, 1)])
        with self.assertRaises(ValueError):
            TemporalNetwork(3, 1, [(True, 0, 1)])
        g = TemporalNetwork(2, 0, [])
        self.assertEqual(g.minimum_cut(0, 1).value, 0)
        with self.assertRaises(ValueError):
            g.minimum_cut(0, 0)

    def test_differential_exact_birth_enumeration(self):
        r = random.Random(29129)
        for _ in range(650):
            k = r.randrange(2, 6)
            T = r.randrange(1, 5)
            events = [(r.randrange(T), r.randrange(k), r.randrange(k))
                      for _ in range(r.randrange(20))]
            s, t = r.sample(range(k), 2)
            g = TemporalNetwork(k, T, events)
            p = g.minimum_cut(s, t)
            vals = []
            free = [u for u in range(k) if u not in (s, t)]
            for xs in itertools.product(range(T + 2), repeat=len(free)):
                birth = dict(zip(free, xs))
                birth[s] = 0
                birth[t] = T + 1
                vals.append(sum(birth[u] <= a and a + 1 < birth[v] for a, u, v in events))
            self.assertEqual(p.value, min(vals))
            self.assertTrue(g.verify(s, t, p))


if __name__ == "__main__":
    unittest.main()
