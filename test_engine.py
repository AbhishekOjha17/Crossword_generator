"""Run in this directory with python -B -m unittest -v."""
from math import comb
from unittest import TestCase

import crossing_lab as lab
import planner as plan


class GeometryAndPlay(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = lab.report()

    def test_single_word_and_same_graph(self):
        left,right = [g["entries"] for g in self.data["layouts"]]
        self.assertEqual([a["answer"] for a,b in zip(left,right)
                          if (a["row"],a["col"])!=(b["row"],b["col"])],["PUNE"])
        for a,b in zip(left,right):
            for k in ("answer","clue","axis","crosses"):
                self.assertEqual(a[k],b[k])
        self.assertEqual(left[0]["id"][:-1],left[1]["id"][:-1])
        self.assertNotEqual(right[0]["id"][:-1],right[1]["id"][:-1])

    def test_illegal_run_and_bad_crossing(self):
        for changed in [("PUNE",4,3,"D"),("PUNE",4,1,"D")]:
            with self.assertRaises(ValueError):
                lab.inspect(lab.BASE[:1]+(changed,)+lab.BASE[2:])

    def test_access(self):
        for name,(allowed,_) in lab.PERSONAS.items():
            for (title,body),(topic,h,b) in zip(lab.visible(name),lab.NEWS):
                self.assertEqual(title,h)
                self.assertEqual(body,b if topic in allowed else "")

    def test_miss_reset_pass_and_stop(self):
        table = lab.prepare(lab.BASE,"Sports")
        trace = []
        self.assertEqual(lab.play((4,2,0,3,1,5,6,7),table,3,trace),(4,False))
        self.assertEqual([z["streak"] for z in trace][:6],[1,2,0,1,2,0])
        self.assertEqual(trace[0]["guess"],"")
        trace.clear()
        self.assertEqual(lab.play((4,2,3,0,1,5,6,7),table,3,trace),(0,True))
        self.assertEqual(len(trace),3)

    def test_paired_counts_and_control(self):
        results = self.data["personas"]
        self.assertEqual([s["band_count"] for s in results["Sports"]["stats"]],[0,18360])
        self.assertEqual(results["Current affairs"]["score_delta_counts"],{0:40320})
        self.assertEqual(self.data["first_mention_control"]["score_delta_counts"],{0:40320})
        self.assertEqual(results["Sports"]["score_delta_counts"][4],504)

    def test_letter_eliminates_a_live_alternative(self):
        a,b = self.data["personas"]["Sports"]["example"]
        self.assertEqual(a["trace"][1]["candidates"],("PURI","PUNE"))
        self.assertEqual(b["trace"][1]["candidates"],("PUNE",))
        self.assertEqual(lab.reader(lab.CLUES[1],"....",lab.visible("Current affairs"))[0],"PUNE")


class Planner(TestCase):
    def test_update_is_immutable_and_unseen_cells_unchanged(self):
        old = plan.Policy()
        k = ("mention",False)
        new = old.update([(k,False),(k,False)])
        self.assertAlmostEqual(new.chance(k),1.6/6)
        self.assertEqual(old.chance(k),.4)
        self.assertEqual(new.chance(("hidden",True)),old.chance(("hidden",True)))
        with self.assertRaises(ValueError):
            new.update([(k,None)])

    def test_exact_without_quitting(self):
        items = (plan.Item("supported"),)*8
        mass = plan.forecast(items,9,plan.Policy(),lambda t,s:t.bit_count())
        for k,p in enumerate(mass):
            self.assertAlmostEqual(p,comb(8,k)*.8**k*.2**(8-k))

    def test_quitting_preserves_mass(self):
        for limit in (3,4,6):
            mass = plan.forecast((plan.Item("hidden",1),)*8,limit,plan.Policy(),
                                 lambda t,s:t.bit_count())
            self.assertAlmostEqual(sum(mass),1)
            self.assertAlmostEqual(mass[0],.8**limit)
        with self.assertRaises(ValueError):
            plan.forecast((plan.Item("mention"),)*8,3,plan.Policy(),lambda t,s:0)

    def test_reject_mean_only(self):
        def certain(n):
            return [int(i==n) for i in range(9)]
        self.assertGreater(plan.utility(list(map(certain,(5,5,6)))),
                           plan.utility(list(map(certain,(4,6,8)))))

    def test_feature_uses_solved_neighbors_only(self):
        for board in lab.alternatives(lab.BASE,1):
            _,links,_ = lab.inspect(board)
            m = plan.distinguishing_neighbors(board,links,1,["PUNE","PURI","GOA"])
            item = plan.Item("mention",m)
            self.assertFalse(plan.feature(item,0)[1])
            self.assertEqual(plan.feature(item,1)[1],board[1][1]==2)
