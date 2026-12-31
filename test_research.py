"""Regression tests for the research pipeline."""
import unittest
from corpus import *
import models

class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=docs()
    def test_no_topic_cluster_crosses_splits(self):
        groups={}
        for r in self.rows:
            self.assertEqual(groups.setdefault(r["group"],r["split"]),r["split"])
        self.assertEqual(len(self.rows),308)
        self.assertEqual(len(set(r["id"] for r in self.rows)),308)
    def test_word_filters(self):
        for w in ("US","K-POP","india1","TOOLONGWORD","NÚÑEZ"):
            self.assertFalse(word(w))
        self.assertTrue(word("ROME"))
    def test_same_attention_budget(self):
        for r in self.rows:
            total=sum(map(len,r["s"]))
            for v in VIEWS:
                seen=read(r["s"],v)
                self.assertEqual(sum(map(len,seen)),total if v=="full" else min(total,BUDGET))
                self.assertTrue(candidates(seen)<=candidates(r["s"]))
    def test_no_gold_in_model_input(self):
        r=self.rows[0]
        for name in VIEWS:
            expected=render(read(r["s"],name))
            changed={**r,"gold":["SPIKE"]}
            self.assertEqual(render(read(changed["s"],name)),expected)
            self.assertNotIn("SPIKE",expected)
    def test_visible_words_only(self):
        ss=[[("ROME","NNP"),("Riga","NNP")]]
        self.assertEqual(models.clean('{"picks":["ROME","rome","LONDON"]}',ss),["ROME"])
        self.assertFalse(models.clean("bad response",ss))
        self.assertFalse(models.clean('{"picks":"ROME"}',ss))
    def test_panel_is_distinct_test_only(self):
        subset=panel(self.rows)
        self.assertEqual(len(subset),6)
        self.assertEqual({d["split"] for d in subset},{"test"})
    def test_full_gold_invariant(self):
        for r in self.rows:
            self.assertTrue(eligible_gold(r))
            self.assertTrue(eligible_gold(r)<=candidates(r["s"]))
    def test_unusable_outputs_cost_points(self):
        from benchmark import score
        self.assertAlmostEqual(score(["ROME"],{"ROME"})["precision"],1/3)
        self.assertEqual(score([],{"ROME"})["reciprocal"],0)
    def test_held_out_idf(self):
        if not (RESULTS/"selector-full.json").exists():self.skipTest("run benchmark first")
        vocab=set().union(*(candidates(r["s"]) for r in self.rows if r["split"]=="train"))
        self.assertEqual(set(load(RESULTS/"selector-full.json")["terms"]),vocab)

