# -*- coding: utf-8 -*-
"""由明文母版生成「入口 + 库」两件套：
   index.html(入口页, 只有口令框)  →  输对跳 lib.html
   lib.html (库页, 数据 AES-GCM 加密) →  只能从入口进，直接打开一律拒绝
用法：python3 gen_split.py [口令]
"""
import os, sys, json, base64, hashlib, zlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

PASS = sys.argv[1] if len(sys.argv) > 1 else 'cysj6256'
OWNER = '729594565@qq.com'
MARK_BASE = '假期未知工作室所有'
SRC = 'out/全部游戏-M3.html'
b64 = lambda b: base64.b64encode(b).decode()

src = open(SRC, encoding='utf-8').read()

# ── 1. 抽出明文数据数组并加密 ──
head = '<script id="libdata">window.__D='
i = src.index(head) + len(head)
j = src.index(';</script>', i)
arr_txt = src[i:j]
n = len(json.loads(arr_txt))
import datetime as _dt
MARK = '%s · %d局版 · %s' % (MARK_BASE, n, _dt.datetime.now().strftime('%Y-%m-%d %H:%M'))

salt, iv = os.urandom(16), os.urandom(12)
kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=150000)
key = kdf.derive(PASS.encode())
co = zlib.compressobj(9, zlib.DEFLATED, 31)   # 31 = gzip 容器，跟前端 DecompressionStream('gzip') 对齐
raw = co.compress(arr_txt.encode()) + co.flush()          # 先 gzip 再加密，体积从 6.3MB 降到 ~1.6MB
ct = AESGCM(key).encrypt(iv, raw, None)
blob = json.dumps({'v': 1, 'n': n, 'z': 1, 'salt': b64(salt), 'iv': b64(iv), 'ct': b64(ct)}, separators=(',', ':'))

lib = src[:i] + blob + src[j:]

# ── 2. 打加密标记 / 清期限签名 / 水印 ──
lib = lib.replace('<meta name="lib-lock" content="">', '<meta name="lib-lock" content="1">', 1)
lib = lib.replace('<meta name="lib-mark" content="">', '<meta name="lib-mark" content="%s">' % MARK, 1)

def _collect_url():
    import json as _j, os as _o
    try:
        u = (_j.load(open('data/collect.json', encoding='utf-8')).get('url') or '').strip()
    except Exception:
        u = ''
    return u or _o.environ.get('COLLECT_URL', '').strip()
_CU = _collect_url()
if _CU:
    lib = lib.replace('<meta name="lib-collect" content="">', '<meta name="lib-collect" content="%s">' % _CU, 1)
assert 'name="lib-lock" content="1"' in lib

# ── 3. 门禁：无票 / 票错 → 拒绝页 ──
GATE_JS = r"""
function gate(msg,sub){
  const u=$('unlock'); u.style.display='flex'; u.classList.add('on');
  document.body.style.overflow='hidden';
  const t=$('boot-tip'); if(t) t.remove();
  u.innerHTML='<div class="ic"><svg width="30" height="30" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2 1 21h22L12 2Zm0 5.5 6.9 11.5H5.1L12 7.5ZM11 10v5h2v-5h-2Zm0 6v2h2v-2h-2Z"/></svg></div>'
   +'<h2>'+msg+'</h2><p>'+sub+'</p>'
   +'<p class="sub">请回到分享入口输入口令进入，或联系管理者 '+OWNER+' 获取最新版本</p>';
}
let TK=(function(){try{return sessionStorage.getItem('builda_pk')||''}catch(e){return ''}})();
if(!TK){try{const hm=location.hash.match(/[#&]k=([^&]+)/);if(hm){TK=decodeURIComponent(hm[1]);try{sessionStorage.setItem('builda_pk',TK)}catch(e){}try{history.replaceState(null,'',location.pathname+location.search)}catch(e){}}}catch(e){}}
const RF=(function(){try{return document.referrer||''}catch(e){return ''}})();
function passOK(){
  /* 有票即视为从入口进来；referrer 若存在则必须同源（防外站直链） */
  if(!RF) return true;
  try{ return new URL(RF).origin===location.origin; }catch(e){ return false; }
}
(async function(){
  if(!TK || !passOK()){ gate('拒绝访问','这个页面只能从分享入口进入，直接打开或转发本页链接是无效的。'); return; }
  try{
    const m=window.__D;
    const k=await deriveKey(TK,b64d(m.salt));
    let pt=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:b64d(m.iv)},k,b64d(m.ct)));
    if(m.z){
      let unz=null;
      try{ if(typeof DecompressionStream!=='undefined'){ unz=new Uint8Array(await new Response(new Blob([pt]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); } }catch(_){}
      if(!unz){ if(window.fflate&&fflate.gunzipSync){ unz=fflate.gunzipSync(pt); } else { gate('浏览器版本过低','当前浏览器不支持解压，请用最新版 Chrome / Edge / Safari 打开。'); return; } }
      pt=unz;
    }
    D=JSON.parse(new TextDecoder().decode(pt)); window.__D=null;
    const u=$('unlock'); u.classList.remove('on'); u.style.display='none'; document.body.style.overflow='';
    boot();
  }catch(e){ gate('通行证已失效','口令已更换或票证过期，请重新从入口进入。'+(e&&e.message?'（'+e.message+'）':'')); }
})();
"""
old = 'if(D) boot(); else showUnlock();'
assert old in lib
lib = lib.replace(old, GATE_JS, 1)

# 库页不需要分享按钮（IS_ENC 里已隐藏，这里再兜一层）
os.makedirs('out', exist_ok=True)
open('out/lib.html', 'w', encoding='utf-8').write(lib)
assert 'showUnlock' in lib  # 函数仍在，但不再被调用

# ── 4. 入口页 ──
GSALT = b'builda-gate-v1'
gver = hashlib.pbkdf2_hmac('sha256', PASS.encode(), GSALT, 150000, 32).hex()

GATE_HTML = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#0b0d12">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="游戏库">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<title>创游世界游戏库 · 入口</title>
<style>
:root{--bg:#0b0d12;--card:#151821;--line:#262b36;--on:#e6e9f0;--sub:#8d95a6;--pri:#b6c2ff;--err:#ff8b8b}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{display:grid;place-items:center;padding:24px;padding:max(24px,env(safe-area-inset-top)) max(24px,env(safe-area-inset-right)) max(24px,env(safe-area-inset-bottom)) max(24px,env(safe-area-inset-left));background:
  radial-gradient(1000px 600px at 20% -10%,#1b2340 0%,transparent 60%),var(--bg);
  color:var(--on);font:15px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif}
.box{width:100%;max-width:400px;background:var(--card);border:1px solid var(--line);
  border-radius:24px;padding:28px 24px 22px;box-shadow:0 24px 60px rgba(0,0,0,.55)}
.ic{width:52px;height:52px;border-radius:16px;display:grid;place-items:center;
  background:#1d2436;color:var(--pri);margin-bottom:16px}
h1{font-size:20px;margin:0 0 6px;letter-spacing:.3px}
h1 em{font-style:normal;color:var(--pri)}
p{margin:0 0 18px;color:var(--sub);font-size:13.5px}
label{display:block;font-size:12px;color:var(--sub);margin:0 0 8px;letter-spacing:.6px}
input{width:100%;padding:14px 16px;border-radius:14px;border:1px solid var(--line);
  background:#0f1218;color:var(--on);font-size:16px;letter-spacing:1px;outline:none}
input:focus{border-color:#3b4a72;box-shadow:0 0 0 3px #2a3554}
button{width:100%;margin-top:14px;padding:14px;border:0;border-radius:14px;cursor:pointer;
  background:linear-gradient(180deg,#9fb0ff,#7d90f0);color:#0b0d12;font-size:15px;font-weight:600}
button:disabled{opacity:.62;cursor:default}
.err{min-height:20px;margin:12px 0 0;font-size:13px;color:var(--err)}
.foot{margin:14px 0 0;font-size:11.5px;color:#5d6474;text-align:center;letter-spacing:.4px}
</style></head><body>
<form class="box" id="f" autocomplete="off">
  <div class="ic"><svg width="26" height="26" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2a5 5 0 0 0-5 5v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5Zm-3 8V7a3 3 0 0 1 6 0v3H9Zm9 10H6v-6h12v6Z"/></svg></div>
  <h1>创游世界 <em>游戏库</em></h1>
  <p id="tip">私人分享 · 请输入口令后进入</p>
  <label for="pw">访问口令</label>
  <input id="pw" type="password" inputmode="latin" autocomplete="off" placeholder="输入口令">
  <button id="go" type="submit">进入游戏库</button>
  <p class="err" id="err"></p>
  <p class="foot">仅限授权对象使用 · 逾期链接自动失效<br>© 2026 假期未知工作室 · 保留所有权利</p>
</form>
<script>
(function(){
const SALT_Uint8=Uint8Array.from(atob('__GSALT__'),c=>c.charCodeAt(0));
const VER='__GVER__', OWNER='__OWNER__';
const u=new URLSearchParams(location.search);
const exp=parseInt(u.get('e')||'__DEFAULT_EXP__',10)||0;
const $=id=>document.getElementById(id);
const pad=n=>String(n).padStart(2,'0');
function fmtD(t){const d=new Date(t);return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+' '+pad(d.getHours())+':'+pad(d.getMinutes());}
if(exp){
  if(Date.now()>exp){
    $('tip').textContent='这份链接已过期，请联系管理员获取新链接';
    $('tip').style.color='#ff8b8b'; $('pw').disabled=true; $('go').disabled=true;
    $('err').textContent='有效期至 '+fmtD(exp)+' · '+OWNER;
    return;
  }
  $('tip').textContent='私人分享 · 有效期至 '+fmtD(exp);
}
const hex=u8=>[...new Uint8Array(u8)].map(b=>b.toString(16).padStart(2,'0')).join('');
async function calc(p){
  const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(p),'PBKDF2',false,['deriveBits']);
  const bits=await crypto.subtle.deriveBits({name:'PBKDF2',salt:SALT_Uint8,iterations:150000,hash:'SHA-256'},base,256);
  return hex(bits);
}
if(!crypto||!crypto.subtle){ $('err').textContent='此浏览器内核不支持加密校验(WebCrypto)，请换用 Chrome / 系统浏览器。UA: '+navigator.userAgent.slice(0,110); return; }
$('f').addEventListener('submit',async e=>{
  e.preventDefault();
  const v=$('pw').value.trim().replace(/：/g,':'); if(!v) return;   /* 全角冒号自动转英文 */
  const b=$('go'); b.disabled=true; b.textContent='校验中…'; $('err').textContent='';
  try{
    if(await calc(v)===VER){
      let okS=false;
      try{ sessionStorage.setItem('builda_pk', v); okS=(sessionStorage.getItem('builda_pk')===v); }catch(_){}
      b.textContent='正在进入…';
      location.replace('lib.html'+(exp?'?e='+exp:'')+(okS?'':'#k='+encodeURIComponent(v)));
    }else{
      $('err').textContent='口令不正确'; b.disabled=false; b.textContent='进入游戏库'; $('pw').select();
    }
  }catch(ex){ $('err').textContent='校验失败：'+((ex&&ex.message)||ex)+' · UA: '+navigator.userAgent.slice(0,90); b.disabled=false; b.textContent='进入游戏库'; }
});
})();
</script>
<script>
/* PWA：Service Worker 注册 + 「安装到桌面」按钮 */
(function(){
  if('serviceWorker' in navigator){ try{ navigator.serviceWorker.register('sw.js').catch(function(){}); }catch(e){} }
  var dp=null, btn=null;
  function mk(){
    if(btn) return;
    btn=document.createElement('button'); btn.type='button'; btn.textContent='📲 安装到桌面';
    btn.style.cssText='position:fixed;left:50%;transform:translateX(-50%);bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:70;height:44px;padding:0 20px;border:0;border-radius:999px;background:#7d90f0;color:#0b0d12;font-weight:700;font-size:14px;box-shadow:0 8px 22px rgba(0,0,0,.35);cursor:pointer';
    btn.onclick=function(){ if(!dp) return; dp.prompt(); dp.userChoice.then(function(r){ if(r&&r.outcome==='accepted'&&btn){ btn.remove(); btn=null; } }); dp=null; };
    document.body.appendChild(btn);
  }
  window.addEventListener('beforeinstallprompt',function(e){ e.preventDefault(); dp=e; mk(); });
  window.addEventListener('appinstalled',function(){ if(btn){ btn.remove(); btn=null; } });
})();
</script></body></html>"""

gate = (GATE_HTML
        .replace('__GSALT__', b64(GSALT))
        .replace('__GVER__', gver)
        .replace('__OWNER__', OWNER)
        .replace('__DEFAULT_EXP__', '0'))
open('out/入口.html', 'w', encoding='utf-8').write(gate)

print('lib  MB %.2f  密文 %d 条' % (len(lib) / 1048576, n))
print('gate KB %.1f' % (len(gate) / 1024))