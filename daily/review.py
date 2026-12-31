"""Build a self-contained local reviewer. No story bodies or keys sent to a server."""
from .engine import RUN
from .news import ROOT, save
import json
from pathlib import Path

def load(p):
    return json.loads(p.read_text(encoding="utf8"))

def build(folder):
    records=load(folder/"summary.json")
    items=[]
    for i,row in enumerate(records,1):
        pid=("round-" if folder.name=="learn" else "final-")+str(i)
        puzzle=load(folder/"puzzles"/(pid+".json"))
        audit=load(folder/"audit"/(pid+".json"))
        items.append(dict(row=row,puzzle=puzzle,audit=audit))
    template=Path(__file__).with_name("review.html").read_text(encoding="utf8")
    (folder/"review.html").write_text(template.replace("/*SNAPSHOT*/",json.dumps(items).replace("<","\\u003c")),encoding="utf8")

if __name__=="__main__":build(RUN/"learn")

