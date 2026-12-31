"""Pinned, historical research input. Archive dates are distinct from publisher audits."""
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import Counter
from urllib.parse import urlparse
from hashlib import sha256

import json, re

ROOT=Path(__file__).resolve().parents[1]
TOPICS=("sports","entertainment","current_affairs")
def digest(x):
    return sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

@dataclass(frozen=True)
class Story:
    url:str
    published_date:str
    topic:str
    title:str
    body:str
    def source(self):
        return dict(title=self.title,url=self.url,published_date=self.published_date)

def keys(stories):
    return {k for a in stories for k in (urlparse(a.url).path,a.title.lower(),digest(a.body))}

def permitted(stories,persona):
    domain=persona.removesuffix("_fan")
    if domain not in TOPICS:raise ValueError(persona)
    return tuple((a.title,a.body if a.topic==domain else "") for a in stories)

STOP=set("""There Their Them Its Here None Such Even Now Out Away Those Later Going Would Almost Been Off More Being As Very First Second Third Just Before Former Without United Within Only Until Yet Have Other Over Had Against Back Each Down They And Once Why Since Then There See Some Through Each Where People Rather Ever Every Most Other This Those That More Said Never Going Also Support Amid With Which Between From What Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December Other What Still Told Part Players Years Use Live Today Among This The When Since Until His Her Who Over Under Where World Cup Here Vote From All Live What Which How After Can Why Your Could They Will New May One Open With First Euro European Latest Meet England's These But Read And Last BBC For That Only Have Was Some Article News Amid Says Week Day Said Team Top Tory More Out Key Just What Still Race Most Could Fans Big Final Result Results Into Also You Our Are Its Their Not She But Like Our Now Back Off Next Today Top Music Film Watch Best Has Star Help Two""".upper().split())
@dataclass(frozen=True)
class Entry:
    answer:str
    clue:str
    story:Story
    depth:str
    span:str
    prominence:float

def words(text):
    return re.findall(r"[A-Za-z]+",text.upper())

def extract(stories):
    """Create single-gap clues. Keep a recoverable source span for every choice."""
    pool=[]
    for a in stories:
        heading=set(words(a.title))
        counts=Counter(words(a.body))
        lines=re.split(r'(?<=[.!?])\s+|\n+',a.body)
        lines=[x.strip() for x in lines[:12] if 42<=len(x.strip())<=136 and x.strip().endswith(".")]
        found=set()
        for n,span in enumerate([a.title]+lines):
            if not 6<=len(span.split())<=21 or "___" in span:continue
            if re.search(r"\b(advertisement|external|sign up|privacy|accessibility|click|cookies|newsletter)\b",span,re.I):continue
            if n and span.split()[0] in {"It","He","She","They","This","His","Her","Their","But","We","I","Theft"}:continue
            for m in re.finditer(r"(?<![\w-])[A-Z][a-z]{2,8}(?![\w-])",span):
                w=m.group().upper()
                if m.start()==0 and not re.search(r"(?<=[a-z] )"+m.group()+r"\b",a.body):continue
                if w in STOP or w in found or (n and w in heading):continue
                clue=span[:m.start()]+"___"+span[m.end():]
                if w in re.sub("[^A-Z]","",clue.upper()):continue
                occurrences=counts[w]
                if not occurrences:continue
                if n and len(re.findall(r"\b[A-Z][a-z]+",span))<2:continue
                if not n and occurrences<2:continue
                found.add(w)
                quality=min(occurrences,5)/5 + .25*(4<=len(w)<=7) + .15*(len(clue)<90)
                pool.append(Entry(w,clue,a,"body" if n else "headline",span,quality))
    return sorted(pool,key=lambda e:(-e.prominence,e.answer,e.story.url))

