"""Read public dated section indexes. Never infer the publication date from the URL alone."""
import requests, time, sys
from bs4 import BeautifulSoup
from datetime import datetime, timezone, date
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
from .news import Story, ROOT, save, asdict, re, digest, json, keys
ORIGIN="https://www.theguardian.com"
TRAIN=["2026-12-"+d for d in ("22","23","24","27","28")]
FINAL=["2026-12-"+d for d in ("29","30","31")]
SECTIONS={"sports":["sport","football"],"entertainment":["film","music","tv-and-radio"],
          "current_affairs":["uk/business","technology","politics"]}
CACHE=ROOT/"data"/"recent"
def page(url):
    time.sleep(.48)
    r=requests.get(url,timeout=14,headers={"User-Agent":"NewsCrosswordResearch/0.1"})
    r.raise_for_status()
    return BeautifulSoup(r.content,"html.parser",from_encoding="utf8")
def stamp(day):
    d=date.fromisoformat(day)
    return f"/{d.year}/"+'jan feb mar apr may jun jul aug sep oct nov dec'.split()[d.month-1]+f"/{d.day:02}/"
def parse(s,url,topic,day):
    published=s.select_one('meta[property="article:published_time"]')
    if not published: return
    dt=datetime.fromisoformat(published["content"].replace("Z","+00:00"))
    if not dt.tzinfo or dt.astimezone(timezone.utc).date().isoformat()!=day:return
    title=" ".join(s.select_one("h1").stripped_strings)
    main=s.select_one('[id="maincontent"]') or s.select_one("article")
    if not main:return
    ps=[p for p in main.select("p") if not p.find_parent(["aside","footer","figure","nav","form"])]
    body="\n\n".join(" ".join(p.get_text(" ",strip=True).split()) for p in ps)
    if len(body)<650 or len(title)<23:return
    a=Story(url,day,topic,title,body)
    return dict(**asdict(a),timestamp=published["content"],digest=digest(asdict(a)))
def collect(day,topic,limit=6):
    articles=[];errors=[]
    for section in SECTIONS[topic]:
        try:
            index=page(ORIGIN+"/"+section+stamp(day)+"all")
        except Exception as e:
            errors.append([section,str(e)[:100]]);continue
        urls=dict.fromkeys(urljoin(ORIGIN,a["href"]).split("?")[0] for a in index.select("a[href]"))
        for u in urls:
            if not u.startswith(ORIGIN+"/"+section.split("/")[-1]+stamp(day)):continue
            if re.search("obituary|live-|murder|rape-|killed|dies-|abuse|death-|quiz|letters-|in-pictures",u):continue
            try:
                item=parse(page(u),u,topic,day)
                if item:articles.append(item)
                else:errors.append([u,"no matching publish timestamp or insufficient body"])
            except Exception as e:errors.append([u,str(e)[:100]])
            if len(articles)>=limit:break
        if len(articles)>=limit:break
    print(day,topic,len(articles),errors[:1],flush=True)
    save(CACHE/day/(topic+".json"),dict(articles=articles,errors=errors))

def fetch_dates(days):
    jobs=[(day,t) for day in days for t in SECTIONS if not (CACHE/day/(t+".json")).exists()]
    with ThreadPoolExecutor(3) as executor:
        list(executor.map(lambda j:collect(*j),jobs))
def read_day(day,seen):
    out=[]
    for topic in SECTIONS:
        data=json.loads((CACHE/day/(topic+".json")).read_text(encoding="utf8"))
        for row in data["articles"]:
            a=Story(**{k:row[k] for k in Story.__annotations__})
            if a.topic!=topic or a.published_date!=day or digest(asdict(a))!=row["digest"]:raise ValueError("Snapshot integrity")
            if not keys([a])&seen:out.append(a);seen.update(keys([a]))
    return out
if __name__=="__main__":fetch_dates(sys.argv[1:] or TRAIN)

