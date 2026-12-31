import unittest
from daily.engine import *
from daily.news import Story, permitted, ROOT
from daily.grid import Slot,expand
from daily.player import passages,guess,play
from daily.recent import parse
from bs4 import BeautifulSoup
class Daily(unittest.TestCase):
    def test_dates(self):
        self.assertFalse(set(TRAIN)&set(FINAL))
        self.assertEqual(FINAL[-1],"2026-12-31")
        with self.assertRaises(ValueError):execute(FINAL,RUN,BASE,True)
    def test_permissions(self):
        s=[Story("https://a.test","2026-12-22",t,"Public",t+" secret") for t in TOPICS]
        for p in LIMITS:
            self.assertEqual([b for t,b in permitted(s,p) if b],[p[:-4]+" secret"])
    def test_local_guess(self):
        idx=passages([("Paris wins the event",""),("London wins the event","")])
        self.assertEqual(guess("___ wins the event","P....",idx),"PARIS")
        self.assertEqual(guess("___ wins the event","X....",idx),"")
    def test_miss_stop(self):
        puzzle={"words":[dict(row=i,col=1,direction="across",clue="___",answer="SOME",id=str(i)) for i in range(1,9)]}
        for p,n in LIMITS.items():
            log,trace=play(puzzle,[],p,chooser=lambda *_:"")
            self.assertEqual(len(trace),n);self.assertTrue(log["gave_up"])
    def test_nonmatching_date(self):
        s=BeautifulSoup('<meta property="article:published_time" content="2026-12-19T09:18:12Z">',"html.parser")
        self.assertIsNone(parse(s,"","sports",TRAIN[0]))
    def test_update(self):
        before=copy.deepcopy(BASE)
        after=update(before,{"words":[dict(id="1A",topic="sports")],"plays":[{"words_solved":3}]},
            {"1A":{"depth":"body"}},{"sports_fan":[dict(word="1A",correct=True)]})
        self.assertEqual(before,BASE)
        self.assertEqual(after["observed"]["specialist"],[1,1])
        self.assertEqual(after["rule"],"minimax")
    def test_real_run(self):
        if not (RUN/"learn/summary.json").exists():self.skipTest("Run learning first")
        seen=set()
        for i,d in enumerate(TRAIN,1):
            s=read_day(d,seen)
            b=json.loads((RUN/f"learn/puzzles/round-{i}.json").read_text(encoding="utf8"))
            verify(b,s)
            b["grid"][0]="XXXXXXXXX"
            with self.assertRaises(ValueError):verify(b,s)

