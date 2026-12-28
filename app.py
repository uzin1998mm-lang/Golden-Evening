import os, json, time, urllib.parse
from datetime import datetime, timezone, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler

ADMIN_PASS = "548513"
DATA_FILE = "evening_2d.json"
TIMES = ("5:00 PM", "8:00 PM")
MM_TZ = timezone(timedelta(hours=6, minutes=30))

def today_str(): return datetime.now(MM_TZ).strftime("%Y/%m/%d")

def load_data():
    td = today_str()
    if not os.path.exists(DATA_FILE):
        d = {"date": td, "vals": ["", ""], "history": []}
        save_data(d); return d
    with open(DATA_FILE, "r") as f: d = json.load(f)
    d.setdefault("history", [])
    if d.get("date") != td and datetime.now(MM_TZ).hour >= 8:
        if any(d.get("vals", [])): d["history"] = ([{"date": d["date"], "vals": d["vals"]}] + d["history"])[:60]
        d["date"], d["vals"] = td, ["", ""]; save_data(d)
    return d

def save_data(d):
    with open(DATA_FILE, "w") as f: json.dump(d, f)

def get_public_state(data):
    if datetime.now(MM_TZ).weekday() == 3:
        return {"date": data["date"], "vals": ["Close", "Close"], "rolling_idx": -1}

    now = datetime.now(MM_TZ)
    sec = now.hour * 3600 + now.minute * 60 + now.second
    if sec >= 81000 or sec < 28800:
        return {"date": data["date"], "vals": ["00", "00"], "rolling_idx": -1}
    lock_secs = (61190, 71990)
    pub_vals, rolling_idx = [], -1
    for i in range(2):
        if sec >= lock_secs[i] and data["vals"][i]: pub_vals.append(data["vals"][i])
        else:
            pub_vals.append("")
            if rolling_idx == -1 and (i == 0 or sec >= (lock_secs[0] + 1810)): rolling_idx = i
    return {"date": data["date"], "vals": pub_vals, "rolling_idx": rolling_idx}

MOON_BG = """<svg style="position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;" viewBox="0 0 400 800" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#050814"/><stop offset="45%" stop-color="#0f172a"/><stop offset="80%" stop-color="#1e3a8a"/><stop offset="100%" stop-color="#0284c7"/></linearGradient><radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#fef08a" stop-opacity="0.45"/><stop offset="100%" stop-color="#fef08a" stop-opacity="0"/></radialGradient></defs><rect width="400" height="800" fill="url(#sky)"/><circle cx="315" cy="115" r="85" fill="url(#glow)"/><path d="M325 72 A42 42 0 1 0 355 142 A34 34 0 1 1 325 72 Z" fill="#fef08a"/><circle cx="65" cy="95" r="1.8" fill="#fff" opacity="0.9"/><circle cx="140" cy="60" r="1.4" fill="#fef08a" opacity="0.8"/><circle cx="215" cy="130" r="2" fill="#fff" opacity="0.85"/><circle cx="95" cy="210" r="1.5" fill="#fff" opacity="0.7"/><circle cx="355" cy="240" r="1.8" fill="#fef08a" opacity="0.85"/><circle cx="45" cy="340" r="1.3" fill="#fff" opacity="0.6"/><circle cx="270" cy="310" r="1.6" fill="#fff" opacity="0.75"/><circle cx="180" cy="250" r="1.2" fill="#fef08a" opacity="0.7"/><path d="M0 730 Q100 695 210 725 T400 710 L400 800 L0 800 Z" fill="#090d16" opacity="0.65"/><path d="M0 755 Q130 730 260 755 T400 745 L400 800 L0 800 Z" fill="#050814" opacity="0.9"/></svg>"""

CSS = """<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no'><style>*{box-sizing:border-box;-webkit-user-select:none;user-select:none}input{-webkit-user-select:text;user-select:text}html,body{position:fixed;inset:0;overflow-y:auto;overscroll-behavior:none;font-family:sans-serif;background:#090d16;color:#f8fafc;margin:0;padding:36px 14px 20px;min-height:100vh}.wrap{width:100%;max-width:460px;margin:auto;position:relative;z-index:1}.top{display:flex;align-items:flex-start;justify-content:space-between;padding:4px 0 8px}.brand{display:flex;align-items:center;gap:8px;padding-top:2px}.brand h1{font-size:23px;font-weight:900;color:#fde047;-webkit-text-stroke:1.2px #09090b;paint-order:stroke fill;text-shadow:0 2px 10px rgba(253,224,71,.35);margin:0}.top-btns{display:flex;flex-direction:column;gap:6px;align-items:flex-end}.btn-h{background:rgba(15,23,42,.75);backdrop-filter:blur(6px);border:1.5px solid rgba(254,240,138,.5);color:#fef9c3;padding:6px 12px;border-radius:12px;text-decoration:none;font-size:12px;font-weight:bold;text-align:center;min-width:86px;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.35)}.big{text-align:center;font-size:105px;font-weight:900;color:#fde047;-webkit-text-stroke:2px #09090b;paint-order:stroke fill;text-shadow:0 4px 18px rgba(253,224,71,.4);line-height:1.05;margin:10px 0 14px}.upd{background:rgba(15,23,42,.75);backdrop-filter:blur(6px);border:1.5px solid rgba(224,242,254,.45);border-radius:30px;padding:8px 14px;text-align:center;font-size:13px;color:#f0f9ff;margin:0 auto 22px;max-width:350px;display:flex;align-items:center;justify-content:center;gap:7px;box-shadow:0 4px 12px rgba(0,0,0,.3)}.dot-r{width:9px;height:9px;background:#fb7185;border-radius:50%;display:inline-block;box-shadow:0 0 8px #fb7185}.chk-g{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;background:#22c55e;color:#fff;border-radius:50%;font-size:12px;font-weight:900}.grid{display:grid;grid-template-columns:1fr;gap:14px}.slot{background:linear-gradient(145deg,rgba(15,23,42,.78),rgba(30,58,138,.65));backdrop-filter:blur(8px);border:1.5px solid rgba(254,240,138,.45);border-radius:20px;padding:22px 10px;text-align:center;box-shadow:0 8px 20px rgba(0,0,0,.4)}.sv{font-size:52px;font-weight:900;color:#fde047;-webkit-text-stroke:1.4px #09090b;paint-order:stroke fill;text-shadow:0 3px 8px rgba(0,0,0,.45);line-height:1.1;min-height:58px;display:flex;align-items:center;justify-content:center}.sl{height:1px;background:rgba(254,240,138,.3);margin:10px 24px}.st{font-size:17px;color:#fef9c3;font-weight:bold}.card{background:rgba(15,23,42,.88);backdrop-filter:blur(8px);border:1.5px solid rgba(254,240,138,.5);border-radius:18px;padding:16px;margin-top:10px;color:#f0f9ff}.h-card{background:rgba(15,23,42,.82);backdrop-filter:blur(6px);border:1.5px solid rgba(254,240,138,.45);border-radius:16px;padding:12px;margin-bottom:12px}.h-dt{color:#fde047;font-weight:900;font-size:14px;margin-bottom:8px;display:flex;justify-content:space-between}.h-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}.h-cell{background:rgba(2,6,23,.85);border:1px solid rgba(254,240,138,.35);border-radius:10px;padding:8px 4px;text-align:center}.h-t{font-size:12px;color:#bae6fd}.h-v{font-size:22px;font-weight:900;color:#fde047;-webkit-text-stroke:0.8px #09090b;paint-order:stroke fill;margin-top:2px}.toast{background:#14532d;border:1.5px solid #22c55e;color:#bbf7d0;padding:10px;border-radius:12px;text-align:center;font-weight:bold;margin-bottom:12px;font-size:14px}input,button.adm-btn{width:100%;padding:12px;margin:6px 0;border-radius:12px;border:1.5px solid #7dd3fc;font-size:16px;background:#020617;color:#fff}button.adm-btn{background:linear-gradient(135deg,#fef08a,#eab308);color:#0f172a;font-weight:900;border:none;cursor:pointer}</style><script>document.addEventListener('touchmove',function(e){if(e.target.tagName!=='INPUT'&&!e.target.closest('.scroll-ok'))e.preventDefault();},{passive:false});</script>"""
class WebHandler(BaseHTTPRequestHandler):
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def html(self, h): self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(h.encode())
    def redir(self, u): self.send_response(302); self.send_header("Location", u); self.end_headers()

    def do_GET(self):
        u, data = urllib.parse.urlparse(self.path), load_data()
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/api":
            self.send_response(200); self.send_header("Content-type", "application/json"); self.end_headers(); self.wfile.write(json.dumps(get_public_state(data)).encode()); return
        if u.path == "/save" and q.get("pw", [""])[0] == ADMIN_PASS:
            data["vals"] = [q.get(f"v{i}", [""])[0].strip() for i in range(2)]
            save_data(data); self.redir(f"/admin?pw={ADMIN_PASS}&ok=1"); return
        if u.path == "/history":
            pub = get_public_state(data)
            rows = [{"date": pub["date"], "vals": pub["vals"]}] + data["history"]
            cards = "".join([f"<div class='h-card'><div class='h-dt'><span>🌙 {r['date']}</span><span style='font-size:11px;color:#fde047'>EVENING 2D</span></div><div class='h-grid'>" + "".join([f"<div class='h-cell'><div class='h-t'>{TIMES[i]}</div><div class='h-v'>{r['vals'][i] or '--'}</div></div>" for i in range(2)]) + "</div></div>" for r in rows])
            self.html(f"<html><head><title>History - GOLDEN EVENING 2D</title>{CSS}</head><body class='scroll-ok' oncontextmenu='return false'>{MOON_BG}<div class='wrap'><div class='top'><div class='brand'><h1>🌙 GOLDEN EVENING 2D</h1></div><a href='/' class='btn-h'>Back</a></div><div style='margin-top:8px'>{cards}</div></div></body></html>"); return
        if u.path == "/admin":
            pw = q.get("pw", [""])[0]
            if pw != ADMIN_PASS:
                self.html(f"<html><head>{CSS}</head><body>{MOON_BG}<div class='wrap'><div class='card'><h2 style='text-align:center;color:#fde047'>🔒 ADMIN LOGIN</h2><form action='/admin'><input type='password' name='pw' placeholder='Password'><button class='adm-btn'>ဝင်မည်</button></form></div></div></body></html>"); return
            msg = "<div id='tst' class='toast'>ထည့်ပြီးပါပြီ!</div><script>setTimeout(()=>{let t=document.getElementById('tst');if(t)t.style.display='none';history.replaceState(null,'','/admin?pw="+pw+"');},1000);</script>" if q.get("ok") else ""
            inp = "".join([f"<div style='width:48%;display:inline-block;margin:1%'><label style='font-size:13px;color:#fde047;font-weight:bold'>{TIMES[i]}</label><input name='v{i}' value='{data['vals'][i]}' placeholder='--'></div>" for i in range(2)])
            self.html(f"<html><head>{CSS}</head><body>{MOON_BG}<div class='wrap'><div class='card'><div class='brand' style='justify-content:center;margin-bottom:10px'><h1 style='color:#fde047'>🌙 GOLDEN EVENING 2D</h1></div>{msg}<p style='text-align:center;color:#fde047;margin:0 0 10px;font-weight:bold'>{data['date']} (Auto History)</p><form action='/save'><input type='hidden' name='pw' value='{pw}'><div>{inp}</div><button class='adm-btn'>ထည့်မည်</button></form><p style='text-align:center;margin-top:14px'><a href='/' style='color:#fde047;text-decoration:none;font-weight:bold'>👁️ Public စာမျက်နှာကြည့်ရန်</a></p></div></div></body></html>"); return

        pub = get_public_state(data)
        slots = "".join([f"<div class='slot'><div class='sv' id='s{i}'>—</div><div class='sl'></div><div class='st'>{TIMES[i]}</div></div>" for i in range(2)])

        self.html(f"<html><head><title>GOLDEN EVENING 2D</title>{CSS}</head><body oncontextmenu='return false' onselectstart='return false' ondragstart='return false'>{MOON_BG}<div class='wrap'><div class='top'><div class='brand'><h1>🌙 GOLDEN EVENING 2D</h1></div><div class='top-btns'><a href='/history' class='btn-h'>History</a><button class='btn-h' id='sbtn' onclick='shareApp()'>Share</button></div></div><div class='big' id='big'>00</div><div class='upd'>🕒 Updated = <span id='clk'></span> <span id='ind' class='dot-r'></span></div><div class='grid'>{slots}</div><div style='margin-top:16px;text-align:center;border:1.5px solid #fef08a;border-radius:14px;padding:10px;font-size:13px;color:#fef08a;font-weight:bold;background:rgba(15,23,42,.8)'>ကြာသပတေးနေ့တိုင်းပိတ်ပါသည်</div></div><script>document.addEventListener('contextmenu',e=>e.preventDefault());document.addEventListener('copy',e=>e.preventDefault());function shareApp(){{let u=window.location.href;if(navigator.share)navigator.share({{title:'EVENING 2D',url:u}}).catch(()=>{{}});else if(navigator.clipboard){{navigator.clipboard.writeText(u);let b=document.getElementById('sbtn');b.innerText='Copied';setTimeout(()=>b.innerText='Share',1500);}}}}let st={json.dumps(pub)},step=0;function updTime(){{let n=new Date(),mm=new Date(n.getTime()+(n.getTimezoneOffset()*60000)+(3600000*6.5));let y=mm.getFullYear(),m=String(mm.getMonth()+1).padStart(2,'0'),d=String(mm.getDate()).padStart(2,'0'),hr=mm.getHours(),mn=String(mm.getMinutes()).padStart(2,'0'),sc=String(mm.getSeconds()).padStart(2,'0'),ap=hr>=12?'pm':'am',h12=hr%12||12;document.getElementById('clk').innerText=`${{y}}/${{m}}/${{d}} ${{h12}}:${{mn}}:${{sc}} ${{ap}}`;}}function tick(){{updTime();let r=String(Math.floor(Math.random()*100)).padStart(2,'0'),lf=-1;for(let i=0;i<2;i++){{if(st.vals[i])lf=i;document.getElementById('s'+i).innerText=st.vals[i]?st.vals[i]:(i===st.rolling_idx?r:'—');}}let isFixed=(st.rolling_idx===-1&&lf!==-1);document.getElementById('big').innerText=st.rolling_idx!==-1?r:(lf!==-1?st.vals[lf]:'00');let ind=document.getElementById('ind');if(isFixed){{ind.className='chk-g';ind.innerText='✓';}}else{{ind.className='dot-r';ind.innerText='';}}step^=1;setTimeout(tick,step?2000:3000);}}tick();setInterval(()=>{{fetch('/api').then(r=>r.json()).then(d=>{{st=d;}}).catch(()=>{{}});}},1500);</script></body></html>")

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), WebHandler).serve_forever()
