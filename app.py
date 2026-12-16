import base64, io, json, mimetypes, os, re
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="suhani's birthday", page_icon="🕷️", layout="wide")
st.markdown(
    """<style>
    header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none!important}
    .block-container {padding:0!important; max-width:100%!important}
    html, body, .stApp {background:#fff; overflow:hidden}
    iframe {position:fixed; inset:0; width:100vw; height:100vh; border:0}
    </style>""",
    unsafe_allow_html=True,
)

CONFIG = {
    # PAGE 1
    "men": [
        "https://giphy.com/gifs/chris-evans-WrBSHRLE9gEgM",
        "https://giphy.com/gifs/prettydudesweb-tom-holland-juicy-couture-hwrJbS0ALbqViZ2cjZ",
        "https://giphy.com/gifs/soueunavida-meme-memes-sou-eu-na-vida-V68apGoRyGMivS1JYQ",
        "https://giphy.com/gifs/teen-wolf-derek-hale-tyler-hoechlin-HlJTi4pAxeaac",
        "https://giphy.com/gifs/RespectiveCollective-disco-new-album-kiss-all-the-time-Tgr557gS4jjQDBnnJd",
        "https://giphy.com/gifs/heart-heated-rivalry-hudson-williams-GegI1Y5Snm9nwfsa8n",
        "https://giphy.com/gifs/ice-cream-heated-rivalry-connor-storrie-0qbPsFnuD37VsSeQwT",
        "https://giphy.com/gifs/dylan-obrien-hot-guys-the-internship-XybuqoCObyEPC",
    ],
    "title": "it's suhani's birthday!",

    # PAGE 2
    "videoId": "jPCJIB1f7jk",
    "videoText": "starting this off with the love of your life",

    # PAGE 3
    "spidermanImg": "https://media.giphy.com/media/v1.Y2lkPWVjZjA1ZTQ3YnV4djc3eW4zcDljNG95aWpsbHVjcXY0bnp3dHkxbjhoZGpoN3RwYyZlcD12MV9naWZzX3NlYXJjaCZjdD1n/1nyjYtsGWhzBkh0hkD/giphy.gif",
    "spidermanScale": 1.5,
    "spidermanShift": -12,   # moves the gif left (negative) / right (positive), in % of screen width
    "kissScale": 1.0,
    "bouquet": {"x": 0.82, "y": 0.47, "size": 0.42, "overlay": True},
    "bouquetImg": "flowers.png",
    # "click me" label next to the bouquet. x = how far to move it RIGHT (fraction of the bouquet width),
    # y = how far to move it UP (fraction of the screen height). Tweak these two numbers to fine-tune.
    "claimNudge": {"x": 0.30, "y": 0.05},
    "kissGif": "https://giphy.com/gifs/tom-holland-meme-cute-spiderman-dZLEfrV8WrFvTfpNgj",
    "flowersText": "flowers for my flower",
    # Realistic flowers: put transparent PNGs in the assets folder named flower1.png, flower2.png, ...
    # (any file starting with "flower"), or paste direct PNG links here. Emojis are only the fallback.
    "flowerImgs": [],
    "flowers": ["🌹", "🌸", "🌺", "🌼", "🌷"],
    "bgColor": "#ffffff",

    # PAGE 4  -> suhani's photo goes in the circle
    "cakeScene": "cheesecake-factory.jpg",
    "suhaniPhoto": "suhani.jpeg",
    "focusX": 0.5,   # which part of the cake photo is centred on screen
    "face": {"x": 0.5, "y": 0.26, "size": 0.46},   # size = fraction of the smaller screen side
    "candles": [{"x": 0.485, "y": 0.67}],
    "candleSize": 0.3,
    # The happy birthday song is played automatically (built-in melody, no file needed).
    # When it ends the candle disappears and the fireworks start.
    # Optional: put your own recording here (e.g. "birthday.mp3" in the assets folder) to use it instead.
    "birthdayAudio": "",
    "clapAudio": "",

    # PAGE 5  -> alishba's photo goes on the letter
    "myPhoto": "alishba.jpeg",
    "lipImg": "lips.png",
    "letter": (
        "happy birthday meri jaanu,\n\n"
        "dress sexy, eat amazing food and take some fab pics for me pls, thanks.\n\n"
        "miss you, mwah xoxo"
    ),
    "signoff": "",
    "rainEmojis": ["🎂", "💖", "🕷️", "🧀", "⚡", "🎉", "🌸", "✨"],
}

# Add ?debug=1 to the app URL to see which file each picture really loaded.
DEBUG = bool(st.query_params.get("debug"))

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = [os.path.join(HERE, "assets"), HERE]
EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp3", ".wav", ".m4a", ".ogg", ".heic")
REPORT = []


def find_file(name):
    stem = os.path.splitext(name)[0].lower()
    for d in FOLDERS:
        if not os.path.isdir(d):
            continue
        files = os.listdir(d)
        for f in files:
            if f.lower() == name.lower():
                return os.path.join(d, f)
        for f in files:
            fs, fe = os.path.splitext(f)
            if fs.lower() == stem and fe.lower() in EXT:
                return os.path.join(d, f)
    return None


def sniff(b):
    """Real file type from the first bytes, not from the file name."""
    if b[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:4] == b"GIF8":
        return "image/gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    if b[4:8] == b"ftyp" and b[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"heim", b"heis"):
        return "image/heic"
    return None


def embed(path, key=""):
    with open(path, "rb") as f:
        raw = f.read()
    mime = sniff(raw) or mimetypes.guess_type(path)[0] or "application/octet-stream"
    note = ""
    # shrink big phone photos so the page stays light (a huge page can silently drop later pictures)
    maxdim = 300 if key == "flowerImgs" else 700 if key == "lipImg" else 900 if key == "bouquetImg" else 1500
    if mime in ("image/jpeg", "image/png", "image/webp") and (len(raw) > 400_000 or maxdim < 1500):
        try:
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
            im.thumbnail((maxdim, maxdim))
            buf = io.BytesIO()
            if im.mode in ("RGBA", "LA", "P"):
                im.save(buf, "PNG", optimize=True)
                mime = "image/png"
            else:
                im.convert("RGB").save(buf, "JPEG", quality=84)
                mime = "image/jpeg"
            raw = buf.getvalue()
            note = " (resized)"
        except Exception as e:
            note = f" (not resized: {e})"
    if mime == "image/heic":
        note += " WARNING: this is a HEIC file, browsers cannot show it. Re-save it as a real .jpg"
    return f"data:{mime};base64," + base64.b64encode(raw).decode(), f"{mime}, {len(raw)//1024}KB{note}"


def resolve(v, key=""):
    if isinstance(v, dict):
        return {k: resolve(x, k) for k, x in v.items()}
    if isinstance(v, list):
        return [resolve(x, key) for x in v]
    if isinstance(v, str) and v:
        m = re.match(r"https?://(?:www\.)?giphy\.com/gifs/([^/?#]+)", v)
        if m:
            return f"https://media.giphy.com/media/{m.group(1).split('-')[-1]}/giphy.gif"
        if not v.startswith(("http://", "https://", "data:")) and len(v) < 200 and v.lower().endswith(EXT):
            p = find_file(v)
            if not p:
                print(f"[assets] NOT FOUND: {v}  (looked in {FOLDERS})")
                REPORT.append(f"{key}: {v} NOT FOUND")
                return "__missing__:" + v
            data, info = embed(p, key)
            print(f"[assets] {key}: {v} -> {p} [{info}]")
            REPORT.append(f"{key}: {os.path.basename(p)} [{info}]")
            return data
    return v


HTML = r"""
<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@500;700&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/canvas-confetti/1.9.2/confetti.browser.min.js"></script>
<script src="https://www.youtube.com/iframe_api"></script>
<style>
:root{--red:#e11d2e;--pink:#e0457b;--ink:#111}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%;overflow:hidden;background:#fff;color:var(--ink);font-family:'Caveat','Comic Sans MS',cursive;font-weight:700}
.scene{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none;transition:opacity .9s ease;overflow:hidden}
.scene.on{opacity:1;pointer-events:auto}
#fx{position:fixed;inset:0;z-index:45;pointer-events:none;overflow:hidden}
.rain{position:absolute;top:0;animation:fall linear forwards;will-change:transform}
@keyframes fall{from{transform:translate3d(0,-12vh,0) rotate(0)}to{transform:translate3d(var(--dx),115vh,0) rotate(var(--rot))}}
.glow{color:#fff;text-shadow:0 4px 18px #000c,0 0 44px #000a}
.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;transition:opacity .5s}
.vol{display:flex;align-items:center;gap:5px;font-size:16px;color:#555}
#s3,#s4{background:#fff}
.aim{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.aim path{fill:none;stroke:var(--ac,#e11d2e);stroke-width:6;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;animation:draw 2.4s ease-in-out infinite}
.hint{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#999;font-size:30px;text-align:center;padding:0 10vw}
@keyframes draw{0%{stroke-dashoffset:1}60%,100%{stroke-dashoffset:0}}

/* 1 */
#s1{cursor:pointer}
.tile{position:absolute;object-fit:cover;border-radius:26px;box-shadow:0 8px 26px #0003}
.ph{background:#f5a3b8}
#t1{position:absolute;inset:0;display:flex;flex-wrap:wrap;align-content:center;justify-content:center;text-align:center;font-size:min(12vw,24vh);line-height:.95;padding:0 6vw;transform:rotate(-3deg);pointer-events:none;z-index:5}
#t1 .w{display:inline-block;white-space:nowrap;margin:0 .12em}
#t1 .ch{display:inline-block;animation:drop .9s cubic-bezier(.2,1.6,.4,1) both,wave 3.2s ease-in-out infinite;animation-delay:calc(var(--i)*70ms),calc(1.8s + var(--i)*140ms)}
@keyframes drop{from{opacity:0;transform:translateY(-45vh) rotate(-35deg) scale(.3)}to{opacity:1;transform:none}}
@keyframes wave{0%,100%{transform:translateY(0) rotate(0)}50%{transform:translateY(-1.6vh) rotate(-3deg)}}

/* 2 */
#s2{background:#fff}
#t2{color:var(--pink);position:absolute;z-index:4;left:5vw;top:7vh;width:40vw;font-size:min(10vw,20vh);line-height:.9;transform:rotate(-4deg);transform-origin:0 0;animation:float 6s ease-in-out infinite;pointer-events:none}
@keyframes float{50%{transform:rotate(-2.5deg) translateY(-8px)}}
#vcard{position:absolute;z-index:2;right:4vw;top:51%;transform:translateY(-50%) rotate(1.5deg);width:min(75vw,128vh);aspect-ratio:16/9;border-radius:22px;overflow:hidden;background:#000;box-shadow:0 24px 54px #0003;cursor:default}
#yt,#vcard iframe{width:100%;height:100%;border:0;pointer-events:none}
#vplay{position:absolute;inset:0;z-index:5;display:none;flex-direction:column;align-items:center;justify-content:center;gap:8px;background:#0007;color:#fff;font-size:28px;cursor:pointer;text-shadow:0 2px 8px #000a}
#vplay.snd{background:transparent;justify-content:flex-end;padding-bottom:10px;font-size:22px}
#vplay.snd .pb{display:none}
#vplay .pb{width:72px;height:72px;border-radius:50%;background:#e0457b;display:flex;align-items:center;justify-content:center;box-shadow:0 6px 18px #0006}
#vplay .pb svg{width:34px;height:34px;fill:#fff;margin-left:4px}
.w1{animation:wv 1.4s infinite;opacity:0}.w2{animation-delay:.35s}.w3{animation-delay:.7s}
@keyframes wv{0%,100%{opacity:0}40%,70%{opacity:1}}

/* 3 */
#bg3{transform-origin:35% 50%;object-position:35% 50%}
#bq{position:absolute;cursor:pointer;transform-origin:50% 90%;animation:bpop 1.8s ease-in-out infinite alternate;text-align:center;line-height:1;user-select:none;transition:opacity .35s}
#bq img{display:block;width:100%;height:100%;object-fit:contain;filter:drop-shadow(10px 16px 14px #0006)}
@keyframes bpop{from{transform:rotate(-8deg) scale(.95) translateY(6px)}to{transform:rotate(-3deg) scale(1.04) translateY(-6px)}}
.clk{display:flex;flex-direction:column;align-items:center;gap:1px;font-size:19px;line-height:1}
.clk svg{width:22px;height:29px;fill:none;stroke:currentColor;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;animation:nudge 1.2s ease-in-out infinite}
@keyframes nudge{50%{transform:translateY(3px)}}
#claim{position:absolute;pointer-events:none;color:#000;flex-direction:row;align-items:flex-end;gap:3px}
#claim{gap:6px;align-items:center}
#claim svg{width:110px;height:36px;stroke-width:3.2;animation:nudgeX 1.6s ease-in-out infinite}
#claim .sh{stroke-dasharray:1;animation:draw 2.6s ease-in-out infinite}
#claim .hd{stroke-dasharray:1;animation:drawHead 2.6s ease-in-out infinite}
@keyframes drawHead{0%,55%{stroke-dashoffset:1}72%,100%{stroke-dashoffset:0}}
@keyframes nudgeX{50%{transform:translateX(3px)}}
#flowersTxt{position:absolute;left:0;right:0;bottom:4vh;text-align:center;font-size:min(10vw,18vh);line-height:1;display:none;animation:float2 5s ease-in-out infinite;pointer-events:none;color:#111}
@keyframes float2{50%{transform:translateY(-10px) scale(1.02)}}

/* 4 */
#bg4{object-fit:cover}
#face{position:absolute;border-radius:50%;background:#e0457b;display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px;text-align:center;box-shadow:0 8px 24px #0005;overflow:hidden}
#face img{width:100%;height:100%;object-fit:cover;display:block}
.cndl{position:absolute;transition:opacity .7s,transform .7s}
.cndl.off{opacity:0;transform:translateY(-14px) scale(.8);pointer-events:none}
.fl{transform-box:fill-box;transform-origin:50% 100%;animation:fk .5s ease-in-out infinite alternate}
@keyframes fk{from{transform:scale(1,1) skewX(-4deg)}to{transform:scale(.9,1.12) skewX(5deg)}}
#fwc{position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:70;pointer-events:none}
#tip{position:fixed;left:10px;bottom:10px;z-index:99;background:#000c;color:#fff;font:14px monospace;padding:6px 10px;border-radius:8px;display:none}
#dbg{position:fixed;left:6px;top:6px;z-index:999;background:#000d;color:#0f0;font:12px/1.4 monospace;padding:8px 10px;border-radius:8px;max-width:92vw;white-space:pre-wrap;pointer-events:none}

/* rotate pages + phone tweaks */
.rot{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4vh;text-align:center;padding:0 8vw}
.rot p{font-size:min(10vw,9vh);line-height:1.05;color:var(--pink)}
.hrt{color:var(--red);font-size:.8em;letter-spacing:.05em}
.phone{position:relative;width:70px;height:120px;border-radius:16px;background:#111}
.phone i{position:absolute;inset:7px;border-radius:10px;background:linear-gradient(135deg,#e11d2e,#e0457b)}
.p1{animation:turnH 2.8s ease-in-out infinite}.p2{animation:turnV 2.8s ease-in-out infinite}
@keyframes turnH{0%,20%{transform:rotate(0)}60%,100%{transform:rotate(-90deg)}}
@keyframes turnV{0%,20%{transform:rotate(-90deg)}60%,100%{transform:rotate(0)}}
@media (orientation:portrait){#t1{font-size:19vw}}
@media (orientation:landscape) and (max-height:500px){.rot p{font-size:8vh}.phone{width:50px;height:86px}}

/* 5 */
#cardw{position:absolute;inset:0;animation:rise 1.3s cubic-bezier(.2,.9,.3,1.1) both}
@keyframes rise{from{opacity:0;transform:translateY(70px) scale(.93)}to{opacity:1;transform:none}}
#card{position:absolute;left:50%;top:50%;width:min(470px,82vw);height:min(58vh,470px);transform:translate(-50%,-50%) rotate(-2deg);background:#fffef8 repeating-linear-gradient(transparent 0 31px,#cfe3f5 31px 32px);box-shadow:0 22px 54px #e0457b33;padding:94px 24px 24px 52px;animation:sway 7s ease-in-out infinite;color:var(--pink);font-size:clamp(20px,2.9vh,29px);line-height:32px;white-space:pre-wrap}
#card:before{content:"";position:absolute;left:36px;top:0;bottom:0;border-left:2px solid #f4a6a699}
@keyframes sway{0%,100%{transform:translate(-50%,-50%) rotate(-2.4deg)}50%{transform:translate(-50%,-50%) rotate(-1.4deg)}}
#me{position:absolute;z-index:3;right:-14px;bottom:-26px;width:min(30vw,140px);height:min(30vw,140px);border-radius:50%;object-fit:cover;background:#f6a;display:flex;align-items:center;justify-content:center;font-size:16px;color:#fff;text-align:center;box-shadow:0 10px 24px #0003}
#lip{position:absolute;z-index:2;right:-14px;top:-30px;width:min(34vw,170px);transform:rotate(14deg);animation:stamp 1s .9s cubic-bezier(.2,1.6,.4,1) both,beat 3.4s 2.2s ease-in-out infinite}
@keyframes stamp{from{opacity:0;transform:rotate(14deg) scale(1.9)}to{opacity:.96;transform:rotate(14deg) scale(1)}}
@keyframes beat{50%{transform:rotate(14deg) scale(1.08)}}
</style></head><body>
<div id="fx"></div><canvas id="fwc"></canvas>

<div class="scene on" id="s1"><div id="t1" class="glow"></div></div>

<div class="scene rot" id="r1"><div class="phone p1"><i></i></div><p>tilt ur phone and turn on the sound<br><span class="hrt">&lt;&lt;&lt;&lt;33333</span></p></div>
<div class="scene rot" id="r2"><div class="phone p2"><i></i></div><p>tilt ur phone and turn on the sound<br><span class="hrt">&lt;&lt;&lt;&lt;33333</span></p></div>

<div class="scene" id="s2">
  <div id="t2"></div>
  <div id="vcard" onclick="event.stopPropagation()"><div id="yt"></div><div id="vplay" onclick="tapPlay(event)"><div class="pb"><svg viewBox="0 0 24 24"><path d="M7 4l13 8-13 8z"/></svg></div><b id="vplayTxt">tap to play</b></div></div>
</div>

<div class="scene" id="s3">
  <img class="bg" id="bg3" alt=""><div class="hint" id="h3">add spidermanImg in app.py</div>
  <div id="bq" onclick="claimBouquet(event)"></div>
  <div id="claim" class="clk"><b>click me</b><svg viewBox="0 0 110 36"><path class="sh" pathLength="1" d="M3 27C14 9 33 4 52 10C68 15 80 24 94 16C99 13 102 11 105 9"/><path class="hd" pathLength="1" d="M92 3C97 4 102 7 105 9C103 14 101 19 99 24"/></svg></div>
  <div id="flowersTxt"></div>
</div>

<div class="scene" id="s4">
  <img class="bg" id="bg4" alt=""><div class="hint" id="h4">add cakeScene in app.py</div>
  <div id="face"></div><div id="candleLayer"></div>
</div>

<div class="scene" id="s5"><div id="cardw"><div id="card"><span id="letter"></span></div></div></div>
<div id="tip"></div>
<div id="dbg" style="display:none"></div>

<script>
const C=__CONFIG__;
const $=id=>document.getElementById(id);
const COLORS=['#e11d2e','#ffd400','#00c2ff','#7cff4d','#ff6ad5','#ffffff','#ff8a00','#9b5cff','#e0457b'];
const MISS=[];
(function clean(o){for(const k in o){const v=o[k];if(typeof v==='string'&&v.startsWith('__missing__:')){MISS.push([k,v.slice(12)]);o[k]=''}else if(v&&typeof v==='object')clean(v)}})(C);
const missing=k=>{const m=MISS.find(x=>x[0]===k);return m?m[1]+' not found':''};
const PHONE=(matchMedia('(pointer:coarse)').matches||navigator.maxTouchPoints>0)&&Math.min(screen.width,screen.height)<700;
const SC=['s1','s2','s3','s4','s5','r1','r2'],ORDER=[0,5,1,2,6,3,4];
let cur=0,player=null,loops=[],timers=[],bd,clap,claimed=false,blown=false,gesture=false;
addEventListener('pointerdown',()=>{gesture=true;try{player&&player.unMute&&player.unMute()}catch(e){}},true);
const cf=o=>{try{confetti(Object.assign({colors:COLORS,zIndex:60},o))}catch(e){}};

// ---------- debug box (only with ?debug=1) ----------
const DBG=[];
function dbg(line){
  if(!C.debug)return;
  DBG.push(line);const d=$('dbg');d.style.display='block';d.textContent=DBG.join('\n');
}
if(C.debug)(C.report||[]).forEach(r=>dbg('file  '+r));

function rain(set,n){
  for(let i=0;i<n;i++){
    const s=document.createElement('span');s.className='rain';
    const pick=set[Math.floor(Math.random()*set.length)];
    const isImg=/^(data:|https?:)/.test(pick);
    if(isImg){const im=new Image();im.src=pick;im.style.cssText='width:100%;display:block';s.appendChild(im)}else s.textContent=pick;
    const d=5+Math.random()*4;
    s.style.cssText=`left:${Math.random()*100}vw;${isImg?'width:'+(70+Math.random()*60)+'px':'font-size:'+(26+Math.random()*30)+'px'};animation-duration:${d}s;--dx:${Math.random()*160-80}px;--rot:${Math.random()*500-250}deg`;
    $('fx').appendChild(s);setTimeout(()=>s.remove(),d*1000);
  }
}
function confettiFall(){cf({particleCount:7,angle:90,spread:140,startVelocity:10,gravity:.45,drift:(Math.random()-.5),ticks:500,origin:{x:Math.random(),y:-.05},shapes:['star','circle','square'],scalar:1.1})}
function firework(){
  const x=.08+Math.random()*.84,y=.08+Math.random()*.5,col=[COLORS[Math.floor(Math.random()*COLORS.length)],'#ffffff','#ffd400'];
  cf({particleCount:130,spread:360,startVelocity:38,gravity:.8,decay:.91,ticks:130,origin:{x,y},colors:col,shapes:['circle'],scalar:1.1});
  cf({particleCount:30,spread:360,startVelocity:16,gravity:.7,decay:.92,ticks:90,origin:{x,y},colors:['#ffffff'],shapes:['star'],scalar:.8});
}
const FW={parts:[],run:false,d:1};
function fwResize(){const c=$('fwc');FW.d=window.devicePixelRatio||1;c.width=innerWidth*FW.d;c.height=innerHeight*FW.d}
function fwBurst(x,y,out){
  const hue=Math.random()*360,n=80+(Math.random()*40|0);
  for(let i=0;i<n;i++){const a=Math.PI*2*i/n+Math.random()*.08,v=1.5+Math.random()*4.5;
    out.push({x,y,vx:Math.cos(a)*v,vy:Math.sin(a)*v,life:1,decay:.009+Math.random()*.01,hue:hue+Math.random()*50-25,size:2+Math.random()*2.2,g:.05,spark:false});}
  for(let i=0;i<40;i++){const a=Math.random()*Math.PI*2,v=.5+Math.random()*3.2;
    out.push({x,y,vx:Math.cos(a)*v,vy:Math.sin(a)*v,life:1.2,decay:.006+Math.random()*.006,hue:45,size:1.2+Math.random()*1.6,g:.035,spark:true});}
}
function fwLaunch(){
  if(!FW.run)return;
  FW.parts.push({rocket:true,x:innerWidth*(.1+Math.random()*.8),y:innerHeight+10,vx:(Math.random()-.5)*1.2,vy:-(8+Math.random()*3),ty:innerHeight*(.1+Math.random()*.4)});
}
function fwFrame(){
  if(!FW.run)return;
  const c=$('fwc'),g=c.getContext('2d'),W=innerWidth,H=innerHeight;
  g.setTransform(FW.d,0,0,FW.d,0,0);g.clearRect(0,0,W,H);
  const keep=[],add=[];
  for(const p of FW.parts){
    if(p.rocket){
      p.x+=p.vx;p.y+=p.vy;
      add.push({x:p.x,y:p.y,vx:0,vy:.4,life:.8,decay:.06,hue:40,size:2.2,g:0,spark:false});
      if(p.y<=p.ty)fwBurst(p.x,p.y,add);else keep.push(p);
      continue;
    }
    p.x+=p.vx;p.y+=p.vy;p.vy+=p.g;p.vx*=.985;p.life-=p.decay;
    if(p.life>0){
      const al=Math.min(1,p.life)*(p.spark&&Math.random()<.4?.35:1);
      g.fillStyle=`hsla(${p.hue},100%,${p.spark?80:62}%,${al})`;
      g.beginPath();g.arc(p.x,p.y,p.size,0,6.283);g.fill();keep.push(p);
    }
  }
  for(let i=0;i<2;i++)add.push({x:Math.random()*W,y:-5,vx:(Math.random()-.5)*.6,vy:1+Math.random()*2,life:1.8,decay:.004,hue:[45,330,190,300][Math.floor(Math.random()*4)],size:1+Math.random()*1.8,g:0,spark:true});
  FW.parts=keep.concat(add);
  requestAnimationFrame(fwFrame);
}
function fwStart(){
  FW.run=true;fwResize();
  for(let i=0;i<5;i++)timers.push(setTimeout(fwLaunch,i*160));
  loops.push(setInterval(fwLaunch,300));
  requestAnimationFrame(fwFrame);
}
function fwStop(){FW.run=false;FW.parts=[];const c=$('fwc');c.getContext('2d').clearRect(0,0,c.width,c.height)}
addEventListener('resize',()=>{if(FW.run)fwResize()});
function bigBurst(){
  [.2,.5,.8].forEach(x=>cf({particleCount:110,spread:100,origin:{x,y:.65},shapes:['star','circle','square'],scalar:1.2}));
  cf({particleCount:80,spread:360,startVelocity:15,gravity:.5,origin:{x:.5,y:.4},colors:['#ffd700','#fff','#ffe9a8','#ff6ad5'],shapes:['star'],scalar:.8});
}

// ---------- happy birthday song (built-in melody, or your own file via C.birthdayAudio) ----------
// [frequency in Hz, length in beats]
const SONG=[
  [392,.75],[392,.25],[440,1],[392,1],[523.25,1],[493.88,2],
  [392,.75],[392,.25],[440,1],[392,1],[587.33,1],[523.25,2],
  [392,.75],[392,.25],[783.99,1],[659.25,1],[523.25,1],[493.88,1],[440,1],
  [698.46,.75],[698.46,.25],[659.25,1],[523.25,1],[587.33,1],[523.25,2]
];
const BEAT=.55;
let actx=null,songNodes=[];
function startSong(){
  stopSong();
  if(bd){bd.currentTime=0;bd.play().catch(()=>{});return}
  let total=0;SONG.forEach(s=>total+=s[1]);
  try{
    actx=actx||new (window.AudioContext||window.webkitAudioContext)();
    if(actx.state==='suspended')actx.resume();
    let t=actx.currentTime+.4;
    SONG.forEach(([f,d])=>{
      const len=d*BEAT;
      [[f,.22,'sine'],[f*2,.07,'triangle']].forEach(([fr,vol,type])=>{
        const o=actx.createOscillator(),g=actx.createGain();
        o.type=type;o.frequency.value=fr;
        g.gain.setValueAtTime(0,t);
        g.gain.linearRampToValueAtTime(vol,t+.02);
        g.gain.exponentialRampToValueAtTime(.0001,t+len*.95);
        o.connect(g);g.connect(actx.destination);
        o.start(t);o.stop(t+len);
        songNodes.push(o);
      });
      t+=len;
    });
  }catch(e){}
  // when the song ends: candle goes away + fireworks
  timers.push(setTimeout(()=>{if(cur===3)blowCandles()},(total*BEAT+.9)*1000));
}
function stopSong(){
  songNodes.forEach(o=>{try{o.stop()}catch(e){}});songNodes=[];
  if(bd){try{bd.pause()}catch(e){}}
}

// ---------- flow ----------
function go(n){
  loops.forEach(clearInterval);timers.forEach(clearTimeout);loops=[];timers=[];
  $('fx').innerHTML='';$('fx').style.mixBlendMode='';fwStop();
  SC.forEach((id,i)=>$(id).classList.toggle('on',i===n));
  cur=n;
  if(n===5)loops.push(setInterval(()=>{if(innerWidth>innerHeight)next()},300));
  if(n===6)loops.push(setInterval(()=>{if(innerHeight>innerWidth)next()},300));
  if(n===0){
    bigBurst();setTimeout(bigBurst,600);
    loops.push(setInterval(confettiFall,260));
    rain(C.rainEmojis,8);loops.push(setInterval(()=>rain(C.rainEmojis,2),600));
    timers.push(setTimeout(next,10000));
  }
  if(n===1)startVideo();
  if(n!==3){stopSong();if(clap){clap.pause();clap.currentTime=0}}
  if(n===3)startSong();
  if(n===2||n===3||n===4)layout();
  if(n===4){bigBurst();rain(C.rainEmojis,8);loops.push(setInterval(()=>rain(C.rainEmojis,2),600));loops.push(setInterval(confettiFall,400))}
}
function next(){let i=ORDER.indexOf(cur)+1,n=ORDER[i];if(n===undefined)return;if((n===5||n===6)&&!PHONE)n=ORDER[++i];if(n!==undefined)go(n)}

// ---------- 1 ----------
(function(){
  let n=0;
  $('t1').innerHTML=C.title.split(' ').map(w=>'<span class="w">'+[...w].map(c=>`<span class="ch" style="--i:${n++}">${c}</span>`).join('')+'</span>').join(' ');
  let seed=11;const r=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
  const pool=C.men.filter(Boolean);if(!pool.length)pool.push('');
  for(let i=pool.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[pool[i],pool[j]]=[pool[j],pool[i]]}
  const cols=6,rows=4,cw=100/cols,ch=100/rows;let k=0;
  const add=(cx,cy,w,h)=>{
    const src=pool[k++%pool.length];
    const e=src?document.createElement('img'):document.createElement('div');
    e.className='tile'+(src?'':' ph');
    if(src){e.src=src;e.style.background='hsl(350 85% 93%)'}
    Object.assign(e.style,{width:w+'vw',height:h+'vh',left:(cx-w/2)+'vw',top:(cy-h/2)+'vh',transform:`rotate(${r()*12-6}deg)`,zIndex:Math.floor(r()*4)});
    $('s1').insertBefore(e,$('t1'));
  };
  for(let i=0;i<cols;i++)for(let j=0;j<rows;j++)add((i+.5)*cw+(r()*5-2.5),(j+.5)*ch+(r()*5-2.5),cw*1.7,ch*1.7);
  for(let i=0;i<6;i++)add(r()*100,r()*100,16+r()*10,26+r()*18);
})();
$('s1').onclick=()=>{if(cur===0)next()};

// ---------- 2: no clicking, moves on only when the video ends ----------
$('t2').textContent=C.videoText;
function showPlay(sound){
  const v=$('vplay');$('vplayTxt').textContent=sound?'tap for sound':'tap to play';
  v.classList.toggle('snd',!!sound);v.style.display='flex';
}
function checkPlay(){
  if(cur!==1||!player||!player.getPlayerState)return;
  try{
    if(player.getPlayerState()!==1)showPlay(false);
    else if(player.isMuted&&player.isMuted())showPlay(true);
    else $('vplay').style.display='none';
  }catch(e){}
}
function tapPlay(e){
  if(e)e.stopPropagation();
  gesture=true;
  try{player.unMute();player.setVolume(100);player.playVideo()}catch(x){}
  $('vplay').style.display='none';
  setTimeout(checkPlay,1200);
}
function startVideo(){
  if(!C.videoId){$('yt').innerHTML='<div style="color:#fff;font-size:28px;padding:30px">add your youtube video id in app.py</div>';return}
  if(player){player.playVideo();setTimeout(checkPlay,1500);return}
  // tries to start WITH sound (she has already tapped the first page). if the phone blocks it, a tap-to-play button shows up.
  const mk=()=>{player=new YT.Player('yt',{videoId:C.videoId,playerVars:{autoplay:1,mute:gesture?0:1,controls:0,rel:0,modestbranding:1,playsinline:1,disablekb:1},
    events:{onReady:e=>{e.target.playVideo();const f=e.target.getIframe&&e.target.getIframe();if(f)f.style.pointerEvents='none';setTimeout(checkPlay,2000)},
      onStateChange:e=>{if(e.data===0&&cur===1)next();if(e.data===1){if(gesture){try{player.unMute()}catch(x){}}setTimeout(checkPlay,800)}if(e.data===2||e.data===5||e.data===-1)setTimeout(checkPlay,1500)}}})};
  window.YT&&YT.Player?mk():window.onYouTubeIframeAPIReady=mk;
}

function aim(id,ax,ay,bx,by){
  const dx=bx-ax,dy=by-ay,cx=(ax+bx)/2-dy*.2,cy=(ay+by)/2+dx*.2;
  const tx=bx-cx,ty=by-cy,tl=Math.hypot(tx,ty)||1,ux=tx/tl,uy=ty/tl,hl=22,rot=(a,x,y)=>[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)];
  const p1=rot(.5,-ux,-uy),p2=rot(-.5,-ux,-uy);
  const ps=$(id).querySelectorAll('path');
  ps[0].setAttribute('d',`M${ax} ${ay}Q${cx} ${cy} ${bx} ${by}`);
  ps[1].setAttribute('d',`M${bx+p1[0]*hl} ${by+p1[1]*hl}L${bx} ${by}L${bx+p2[0]*hl} ${by+p2[1]*hl}`);
}

const FOCUS=C.focusX||.5;
function fit(img){  // cake photo fills the whole screen (cover), centred on the candle
  const W=innerWidth,H=innerHeight,iw=img.naturalWidth||1600,ih=img.naturalHeight||900,k=Math.max(W/iw,H/ih);
  return {k,iw,ih,ox:-(iw*k-W)*FOCUS,oy:-(ih*k-H)*.5};
}
const pt=(f,x,y)=>[f.ox+x*f.iw*f.k,f.oy+y*f.ih*f.k];
const sizeOf=(f,fr)=>fr*f.iw*f.k;
function setBg(img,hint,src,key){if(src){img.src=src;hint.style.display='none'}else{img.style.display='none';if(missing(key))hint.textContent=missing(key)}}
$('bg4').style.objectPosition=(FOCUS*100)+'% 50%';
setBg($('bg3'),$('h3'),C.spidermanImg,'spidermanImg');setBg($('bg4'),$('h4'),C.cakeScene,'cakeScene');
$('bg3').style.transform=`translateX(${C.spidermanShift||0}vw) scale(${C.spidermanScale||1.4})`;

// ---------- 3 ----------
if(C.kissGif){const pre=new Image();pre.src=C.kissGif}
$('bq').innerHTML=C.bouquetImg?`<img src="${C.bouquetImg}" alt="">`:(C.bouquet.overlay?'💐':'');
if(!C.bouquet.overlay&&!C.bouquetImg)$('bq').style.animation='none';
$('flowersTxt').textContent=C.flowersText;
function claimBouquet(e){
  if(e)e.stopPropagation();
  if(claimed)return;claimed=true;
  $('bq').style.opacity=0;$('bq').style.pointerEvents='none';
  $('claim').style.display='none';$('h3').style.display='none';$('s3').style.background=C.bgColor||'#fff';
  if(C.kissGif){const g=$('bg3');g.style.transition='none';g.style.opacity=0;g.onload=()=>{g.style.transform=`scale(${C.kissScale||1})`;g.style.objectPosition='50% 50%';g.style.transformOrigin='50% 50%';layout();g.style.opacity=1};g.src=C.kissGif;g.style.display='block'}
  $('flowersTxt').style.display='block';
  const FL=(C.flowerImgs&&C.flowerImgs.filter(Boolean).length)?C.flowerImgs.filter(Boolean):C.flowers;
  if(/^data:image\/jpeg/.test(FL[0]))$('fx').style.mixBlendMode='multiply';
  rain(FL,10);loops.push(setInterval(()=>rain(FL,3),350));
  timers.push(setTimeout(()=>{$('s3').onclick=()=>{if(cur===2)next()};$('s3').style.cursor='pointer'},400));
  timers.push(setTimeout(()=>{if(cur===2)next()},10000));
}

// ---------- 4: SUHANI's photo (C.suhaniPhoto) goes in the circle ----------
(function(){
  const f=$('face');
  if(C.suhaniPhoto){
    const i=new Image();
    i.onload=()=>dbg('slide 4 circle: loaded OK ('+i.naturalWidth+'x'+i.naturalHeight+')');
    i.onerror=()=>{f.textContent='suhani photo could not load';f.style.fontSize='14px';dbg('slide 4 circle: FAILED to load')};
    i.alt='';i.src=C.suhaniPhoto;f.appendChild(i);
  }else{f.textContent=missing('suhaniPhoto')||'suhani photo missing';f.style.fontSize='14px';dbg('slide 4 circle: no file')}
  C.candles.forEach(()=>{
    const d=document.createElement('div');d.className='cndl';
    d.innerHTML=`<svg viewBox="0 0 40 130" style="width:100%;height:100%;overflow:visible"><rect x="13" y="50" width="14" height="80" rx="5" fill="#e11d2e"/><rect x="13" y="72" width="14" height="7" fill="#fff"/><rect x="13" y="96" width="14" height="7" fill="#fff"/><rect x="19" y="40" width="2" height="12" fill="#111"/><g class="fl"><path d="M20 0C31 15 30 31 20 38C10 31 9 15 20 0Z" fill="#ff8a00"/><path d="M20 14C25 22 25 30 20 33C15 30 15 22 20 14Z" fill="#ffe14d"/></g></svg>`;
    $('candleLayer').appendChild(d);
  });
})();
bd=C.birthdayAudio?new Audio(C.birthdayAudio):null;clap=C.clapAudio?new Audio(C.clapAudio):null;
if(bd){bd.loop=false;bd.onended=()=>{if(cur===3)blowCandles()}}
// runs automatically when the birthday song ends
function blowCandles(){
  if(blown)return;blown=true;
  document.querySelectorAll('.cndl').forEach(c=>c.classList.add('off'));
  if(clap)clap.play().catch(()=>{});
  bigBurst();setTimeout(bigBurst,600);setTimeout(bigBurst,1300);
  fwStart();
  $('s4').style.cursor='pointer';
  $('s4').onclick=()=>{if(cur===3)next()};
}

// ---------- layout ----------
function layout(){
  const W=innerWidth,H=innerHeight;
  const b=C.bouquet,w=Math.min(b.size*W,.75*H),x=b.x*W,y=b.y*H;
  Object.assign($('bq').style,{left:x-w/2+'px',top:y-w/2+'px',width:w+'px',height:w+'px',fontSize:w*.85+'px'});
  const cl=$('claim'),cw=cl.offsetWidth,chh=cl.offsetHeight,nd=C.claimNudge||{x:0,y:0};
  cl.style.left=Math.max(6,x-w*.5-cw-2+nd.x*w)+'px';
  cl.style.top=Math.min(H-chh-8,y+w*.5-chh-nd.y*H)+'px';
  const f=fit($('bg4')),fc=C.face,[fx,fy]=pt(f,fc.x,fc.y),fw=Math.max(fc.size*Math.min(W,H),110);
  Object.assign($('face').style,{left:fx-fw/2+'px',top:fy-fw/2+'px',width:fw+'px',height:fw+'px'});
  const ch=C.candleSize*Math.min(W,H),cwd=ch*.7;
  document.querySelectorAll('.cndl').forEach((d,i)=>{
    const [cx2,cy2]=pt(f,C.candles[i].x,C.candles[i].y);
    Object.assign(d.style,{left:cx2-cwd/2+'px',top:cy2-ch+'px',width:cwd+'px',height:ch+'px'});
  });
}
['bg3','bg4'].forEach(i=>$(i).addEventListener('load',layout));
addEventListener('resize',layout);layout();

// calibrate: press c on a computer, then click the cake photo to read x and y
let calib=false;
document.addEventListener('keydown',e=>{if(e.key==='c'){calib=!calib;$('tip').style.display=calib?'block':'none';$('tip').textContent='calibrate on: click the photo (press c to stop)'}});
document.addEventListener('click',e=>{
  if(!calib||cur!==3)return;
  e.stopPropagation();e.preventDefault();
  const f=fit($('bg4'));
  $('tip').textContent=`"x": ${((e.clientX-f.ox)/(f.iw*f.k)).toFixed(3)}, "y": ${((e.clientY-f.oy)/(f.ih*f.k)).toFixed(3)}`;
},true);

// ---------- 5: ALISHBA's photo (C.myPhoto) goes on the letter ----------
$('letter').textContent=C.letter+C.signoff;
(function(){
  const card=$('card');
  let me;
  if(C.myPhoto){
    me=new Image();me.alt='';
    me.onload=()=>dbg('slide 5 letter: loaded OK ('+me.naturalWidth+'x'+me.naturalHeight+')');
    me.onerror=()=>{dbg('slide 5 letter: FAILED to load');const d=document.createElement('div');d.id='me';d.textContent='alishba photo could not load';d.style.fontSize='12px';me.replaceWith(d)};
    me.id='me';me.src=C.myPhoto;
  }else{
    me=document.createElement('div');me.id='me';me.textContent=missing('myPhoto')||'alishba photo missing';me.style.fontSize='12px';dbg('slide 5 letter: no file');
  }
  card.appendChild(me);
  if(C.lipImg){card.insertAdjacentHTML('beforeend',`<img id="lip" src="${C.lipImg}" alt="">`);return}
  const up="M8 80C30 52 64 30 98 44C110 49 115 57 120 57C125 57 130 49 142 44C176 30 210 52 232 80C205 71 160 66 120 73C80 66 35 71 8 80Z";
  const lo="M12 88C50 81 85 81 120 85C155 81 190 81 228 88C206 128 166 143 120 143C74 143 34 128 12 88Z";
  let ln='',s=7;const rr=()=>{s=(s*16807)%2147483647;return s/2147483647};
  for(let x=14;x<=226;x+=3.6){
    const t=(x-120)/106,sp=t*14;
    ln+=`<path d="M${x} ${74} Q${x+sp*.5} ${58-rr()*6} ${x+sp} ${22+rr()*14}" stroke-dasharray="${6+rr()*14} ${3+rr()*6}"/>`;
    ln+=`<path d="M${x} ${88} Q${x+sp*.3} ${112} ${x+sp*.45} ${146}" stroke-dasharray="${8+rr()*16} ${3+rr()*7}"/>`;
  }
  card.insertAdjacentHTML('beforeend',`<svg id="lip" viewBox="0 0 240 150"><defs>
    <filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="3.5"/></filter>
    <linearGradient id="lg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d11a38"/><stop offset="1" stop-color="#a50c25"/></linearGradient>
    <clipPath id="lc"><path d="${up}"/><path d="${lo}"/></clipPath></defs>
    <g filter="url(#rough)"><path d="${up}" fill="url(#lg)"/><path d="${lo}" fill="url(#lg)"/>
    <g clip-path="url(#lc)" fill="none" stroke="#fffef8" stroke-width="1.5" stroke-linecap="round" opacity=".55">${ln}</g>
    <ellipse cx="120" cy="112" rx="48" ry="11" fill="#ff7b95" opacity=".25" clip-path="url(#lc)"/></g></svg>`);
})();
go(0);
</script></body></html>
"""

cfg = resolve(CONFIG)
cfg["debug"] = DEBUG
cfg["report"] = REPORT
components.html(HTML.replace("__CONFIG__", json.dumps(cfg)), height=800, scrolling=False)
