"""Local web UI with no Streamlit dependency. Serve only on loopback."""
from __future__ import annotations
import argparse, csv, io, json, mimetypes, threading, uuid, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote
from dataclasses import asdict
from engine import (ROOT, DEFAULT_URL, FORMATS, PERSONAS, load_briefs, customize, run_batch,
 read_csv, zip_dir, simulate_performance, parse_performance, rank_performance, select_winners,
 iterate_winners, validate_url, clean_city)

SAMPLE=ROOT/"sample_campaign"
RUNS=ROOT/"runs"
RUNS.mkdir(exist_ok=True)
state={"root":SAMPLE,"busy":False,"progress":0,"total":0,"message":"Ready","error":"","results":None,"winners":[]}
lock=threading.Lock()

def rows():
    p=state["root"]/"manifest.csv"
    return read_csv(p) if p.is_file() else []

def qa():
    p=state["root"]/"qa_report.csv"
    return read_csv(p) if p.is_file() else []

def status():
    with lock:
        result={k:v for k,v in state.items() if k not in ("root","results","winners")}
        result.update({"run_name":"Pre-rendered campaign" if state["root"]==SAMPLE else state["root"].name,
                       "rows":rows(),"qa":qa(),"feedback":state["results"],"winners":state["winners"]})
        return result

def start(briefs,formats,url):
    with lock:
        if state["busy"]:raise ValueError("A generation is already running.")
        if not briefs or not formats or any(f not in FORMATS for f in formats):raise ValueError("Select briefs and valid formats.")
        validate_url(url)
        root=RUNS/uuid.uuid4().hex[:12]
        state.update(busy=True,progress=0,total=len(briefs)*len(formats),message="Rendering…",error="")
    def work():
        try:
            def progress(i,n,c,s):
                with lock:state.update(progress=i,total=n,message=f"{c} · {s}")
            generated,checks=run_batch(briefs,formats,root,url,progress)
            with lock:state.update(root=root,busy=False,message=f"{len(generated)} / {len(checks)} finished",results=None,winners=[])
        except Exception as e:
            with lock:state.update(busy=False,error=str(e),message="Generation failed")
    threading.Thread(target=work,daemon=True).start()

class Handler(BaseHTTPRequestHandler):
    def send(self,data,content_type,status_code=200,name=None):
        if isinstance(data,str):data=data.encode("utf-8")
        self.send_response(status_code);self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        if name:self.send_header("Content-Disposition",f'attachment; filename="{name}"')
        self.end_headers();self.wfile.write(data)
    def json(self,data,status_code=200):
        self.send(json.dumps(data,ensure_ascii=False),"application/json; charset=utf-8",status_code)
    def do_GET(self):
        path=unquote(urlparse(self.path).path)
        try:
            if path=="/":
                self.send((ROOT/"web"/"index.html").read_bytes(),"text/html; charset=utf-8")
            elif path=="/api/status":self.json(status())
            elif path=="/api/briefs":self.json({"briefs":[asdict(b) for b in load_briefs()],"personas":PERSONAS,"url":DEFAULT_URL})
            elif path=="/download":
                if not rows():raise ValueError("No outputs.")
                self.send(zip_dir(state["root"]),"application/zip",name="BellaBona-Creative-Campaign.zip")
            elif path.startswith("/asset/"):
                root=state["root"].resolve();asset=(root/path.removeprefix("/asset/")).resolve()
                if root not in asset.parents or not asset.is_file():raise ValueError("Asset not found.")
                self.send(asset.read_bytes(),mimetypes.guess_type(str(asset))[0] or "application/octet-stream")
            else:self.json({"error":"Not found"},404)
        except (ValueError,OSError) as e:self.json({"error":str(e)},400)
    def do_POST(self):
        path=urlparse(self.path).path
        # Loopback only; prevent arbitrary sites from posting to the local tool.
        if self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}"):
            self.json({"error":"Cross-origin request denied"},403);return
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length>2_000_000:raise ValueError("Request too large.")
            data=json.loads(self.rfile.read(length) or b"{}")
            if path=="/api/generate":
                briefs=load_briefs(data.get("city","Nürnberg"));formats=data.get("formats",[])
                if data.get("mode")=="custom":
                    base=next((b for b in briefs if b.id==data.get("angle")),None)
                    if base is None:raise ValueError("Select an angle.")
                    chosen=[customize(base,data.get("persona",""),data.get("hook",""),data.get("body",""))]
                else:chosen=[b for b in briefs if b.id in data.get("angles",[])]
                start(chosen,formats,data.get("url",DEFAULT_URL))
            elif path=="/api/feedback":
                with lock:
                    if state["busy"]:raise ValueError("Wait for generation.")
                    manifest=rows()
                    raw=simulate_performance(manifest) if data.get("simulate") else list(csv.DictReader(io.StringIO(data.get("csv","").lstrip("\ufeff"))))
                    ranked=rank_performance(parse_performance(raw,manifest)); winners=select_winners(ranked)
                    state["results"]={"source":"SIMULATED · NOT REAL" if data.get("simulate") else "USER-IMPORTED · UNVERIFIED","ranked":ranked}
                    state["winners"]=winners
            elif path=="/api/iterate":
                if not state["winners"]:raise ValueError("Load performance and choose winners first.")
                children=iterate_winners(state["root"],state["winners"])
                start(children,FORMATS,data.get("url",DEFAULT_URL))
            else:raise ValueError("Unknown action.")
            self.json({"ok":True})
        except (ValueError,TypeError,KeyError,json.JSONDecodeError) as e:self.json({"error":str(e)},400)
    def log_message(self,fmt,*args):pass

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args();server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    url=f"http://127.0.0.1:{args.port}/"
    print(f"Creative Studio running at {url} — Ctrl+C to stop.",flush=True)
    if not args.no_browser:threading.Timer(.6,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
