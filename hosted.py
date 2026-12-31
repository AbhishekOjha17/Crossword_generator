"""Free-only OpenRouter runs. Never send article files, environment or player keys."""
from corpus import *
from models import PROMPT, clean
from decimal import Decimal
import os, time, urllib.error, argparse
BASE="https://openrouter.ai/api/v1/"
FREE=("z-ai/glm-5.3:free","nvidia/nemotron-3.5-super-vl:free","liquid/lfm-3-1.7b:free","google/gemma-4-31b-it:free")
def _read_key(name, path):
    """Parse only one named value. Do not expand variables or execute shell text."""
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            k,sep,v=line.strip().partition("=")
            if k.strip()==name and sep:
                value=v.strip().strip(chr(34)+chr(39)).strip()
                if value: return value
    return os.environ.get(name,"").strip()

def get_key(path=ROOT/".env"):
    return _read_key("OPENROUTER_API_KEY", path)

def get_grok_key(path=ROOT/".env"):
    """Direct xAI credential. Never use as an OpenRouter fallback."""
    return _read_key("GROK_API_KEY", path)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None
opener=urllib.request.build_opener(NoRedirect)
def fetch(endpoint,body=None):
    headers={"Content-Type":"application/json"}
    if body is not None:
        key=get_key()
        if not key:raise SystemExit("No OPENROUTER_API_KEY in this process.")
        headers["Authorization"]="Bearer "+key
    req=urllib.request.Request(BASE+endpoint,headers=headers,data=None if body is None else json.dumps(body).encode())
    with opener.open(req,timeout=80) as f: return json.load(f)
def check_free(info):
    return (info["id"] in FREE and info["id"].endswith(":free") and
            all(Decimal(str(info["pricing"][k]))==0 for k in ("prompt","completion")) and
            all(Decimal(str(n or 0))==0 for n in info["pricing"].values()))
def run(names,trial):
    catalog={m["id"]:m for m in fetch("models")["data"]}
    # Read only the locked public benchmark, never private study data.
    rows=panel(docs())
    active=list(names)
    for d in rows:
        for view in ("full","skim","lead"):
            for m in active.copy():
                if m not in catalog or not check_free(catalog[m]):
                    print("Unavailable or not verified free",m,flush=True);active.remove(m);continue
                ss=read(d["s"],view)
                payload={"model":m,"messages":[{"role":"user","content":PROMPT+render(ss)}],"temperature":0,
                    "max_tokens":512,"response_format":{"type":"json_object"},
                    "provider":{"max_price":{"prompt":0,"completion":0,"request":0},"allow_fallbacks":False}}
                ident=digest(json.dumps(payload,sort_keys=True))
                dest=RESULTS/"hosted"/(ident+".json")
                if dest.exists():continue
                time.sleep(3.3)
                t=time.time()
                try:res=fetch("chat/completions",payload)
                except urllib.error.HTTPError as e:
                    if e.code==401: raise SystemExit("OpenRouter rejected authentication. Update the local .env file.") from None
                    print(m,"HTTP",e.code,"pausing this model",flush=True)
                    active.remove(m);continue
                except (OSError,ValueError) as e:
                    print(m,type(e).__name__,flush=True);active.remove(m);continue
                if not res.get("choices"):
                    print(m,"No output",res.get("error",{}).get("code"),flush=True);active.remove(m);continue
                if Decimal(str(res.get("usage",{}).get("cost") or 0))!=0:
                    raise SystemExit("Unexpected cost. Stopping.")
                raw=res["choices"][0]["message"].get("content") or ""
                picks=clean(raw,ss)
                output=dict(model=m,view=view,id=d["id"],picks=picks,seconds=round(time.time()-t,2),
                       resolved_model=res.get("model"),provider=res.get("provider"),finish=res["choices"][0].get("finish_reason"),
                       cost=res.get("usage",{}).get("cost"),key=ident)
                dump(dest,output)
                print(m,d["id"],view,picks,output["finish"],flush=True)
            if trial:return
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--trial",action="store_true")
    parser.add_argument("--models",nargs="+",choices=FREE,default=list(FREE[:2]))
    parser.add_argument("--check-grok",action="store_true",help="Check key presence locally without any API request")
    args=parser.parse_args()
    if args.check_grok:
        print("GROK_API_KEY is set" if get_grok_key() else "GROK_API_KEY is empty")
        raise SystemExit(0)
    run(args.models,args.trial)

