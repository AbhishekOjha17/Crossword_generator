"""Reader-keyphrase research split. No assignment date may enter this corpus."""
import hashlib, json, re, urllib.request, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
URL = "https://codeload.github.com/boudinfl/duc-2001-pre/zip/refs/heads/master"
SHA = "dacea1fd6de3e1d632b6d94b14f812f457f6209f00e1328937806ab46b1ef4ad"
VIEWS = ("lead", "skim", "full")
BUDGET = 96

def dump(path, value):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True)+"\n",encoding="utf8")

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def word(w):
    return bool(re.fullmatch("[A-Za-z]{3,9}", w))

def docs():
    """Group related articles by connected TF-IDF neighbors before assigning splits."""
    DATA.mkdir(exist_ok=True)
    dest = DATA / "duc.zip"
    if not dest.exists():
        with urllib.request.urlopen(URL, timeout=90) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest()!=SHA:
            raise ValueError("Corpus changed. Review the upstream revision before updating the checksum.")
        dest.write_bytes(raw)
    if hashlib.sha256(dest.read_bytes()).hexdigest()!=SHA:
        raise ValueError("Unexpected DUC bytes")
    cache=DATA/"corpus.json"
    if cache.exists():
        return load(cache)
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np
    from scipy.sparse.csgraph import connected_components
    rows=[]
    with zipfile.ZipFile(dest) as z:
        labels=json.loads(z.read(next(i for i in z.namelist() if i.endswith("test.reader.json"))))
        for p in sorted(z.namelist()):
            if not p.endswith(".xml"):
                continue
            doc_id=Path(p).stem
            sentences=[]
            for s in ET.fromstring(z.read(p)).iter("sentence"):
                tokens=[(t.findtext("word"),t.findtext("POS")) for t in s.iter("token")]
                if tokens: sentences.append(tokens)
            gold=sorted({w.upper() for variants in labels[doc_id] for phrase in variants
                         for w in re.findall(r"[a-zA-Z]+",phrase) if word(w)})
            rows.append(dict(id=doc_id,s=sentences,gold=gold))
    X=TfidfVectorizer(stop_words="english",min_df=2,sublinear_tf=True).fit_transform(
        [" ".join(w for s in r["s"] for w,_ in s) for r in rows])
    _,groups=connected_components((X@X.T) >= .28,directed=False)
    ids=sorted(set(groups),key=lambda i:digest("dubdub1"+str(i)))
    counts=Counter(groups)
    totals=Counter()
    splits={}
    for g in ids:
        split="test" if totals["test"]<60 else "dev" if totals["dev"]<40 else "train"
        totals[split]+=counts[g]
        splits[g]=split
    for r,g in zip(rows,groups):
        r.update(group=int(g),split=splits[g])
    dump(cache,rows)
    return rows

def read(sentences,view,budget=BUDGET):
    """Lead and skim get exactly the same number of visible tokens. No labels."""
    if view=="full":
        return sentences
    if view=="lead":
        indices=range(len(sentences))
    elif view=="skim":
        # Attention hypothesis: take the opening, then scan for names, numbers
        # and new nouns. Structural cues are proxies. DUC has no rendered CSS.
        def attraction(i):
            s=sentences[i]
            names=sum(p.startswith("NNP") for w,p in s)
            numbers=sum(p=="CD" for w,p in s)
            return (names+min(2,numbers)+1)/(len(s)+10)**.5 + .35/(i+1)
        indices=[0]+sorted(range(1,len(sentences)),key=lambda i:(-attraction(i),i))
    else:
        raise ValueError(view)
    seen={}
    for i in indices:
        if budget<=0:break
        seen[i]=sentences[i][:budget]
        budget-=len(seen[i])
    return [seen[i] for i in sorted(seen)]

def render(sentences):
    return "\n".join(" ".join(w for w,_ in s) for s in sentences)
def candidates(sentences):
    return {w.upper() for s in sentences for w,p in s if word(w) and p.startswith(("NN","JJ"))}
def eligible_gold(row):
    return set(row["gold"]) & candidates(row["s"])

def panel(rows,n=6):
    # Select on length and ID only. Each complete article fits the shared context.
    sample=[r for r in rows if r["split"]=="test" and 120<=sum(map(len,r["s"]))<=330]
    return sorted(sample,key=lambda r:digest("panel"+r["id"]))[:n]

