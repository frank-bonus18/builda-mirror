import datetime as _dt
DATE_TAG = _dt.date.today().strftime("%Y-%m-%d")
import json, gzip, base64

STOP = set('，。！？、；：,.!?;:~-—_·…（）()【】[]“”"\'\' ')


def clean_title(t, gid=''):
    """平台里有作者拿单个标点当标题，展示时兜底成占位名。"""
    t = (t or '').strip()
    if not t or all(c in STOP for c in t):
        tail = str(gid).split(':')[1] if ':' in str(gid) else ''
        return f'未命名作品 {tail}'.strip()
    return t



games = json.load(open('data/all_games.json'))
bf = json.load(open('data/build_files.json'))
try:
    playable = json.load(open('data/playable.json'))
except Exception:
    playable = {}
BASE = 'https://builda-godot-play.poni.fun/cysj2/release/'

recs = []
for g in games:
    bp = (g.get('buildPrefix') or '').strip('/')
    h = bp.split('/', 1)[1] if bp.startswith('builds/') else ''
    fs = [f for f in (bf.get(h) or []) if not f['path'].endswith('/')]
    packed = any(f['path'].endswith(('.pck', '.unityweb', '.data')) for f in (bf.get(h) or []))
    recs.append([
        g['id'], clean_title(g.get('title'), g.get('id')), g.get('authorName') or '',
        g.get('category') or '', g.get('engine') or '', g.get('orientation') or '',
        'packed' if packed else 'plain',
        len(fs), sum(f['bytes'] for f in fs),
        g.get('plays') or 0,
        g.get('playUrl') or '', (BASE + bp + '/') if bp else '', g.get('bundleUrl') or '',
        g.get('coverUrl') or '', (g.get('desc') or g.get('tagline') or '')[:160],
        1 if playable.get(g['id'], True) else 0,
    ])
# 可试玩的排前面，其次按体积
recs.sort(key=lambda r: (-r[15], -r[8]))

payload = base64.b64encode(gzip.compress(
    json.dumps(recs, ensure_ascii=False, separators=(',', ':')).encode(), 9)).decode()

CAT = {'action': '动作', 'leisure': '休闲', 'other': '其他', 'shoot': '射击', 'simulation': '模拟',
       'sandBox': '沙盒', 'survival': '生存', 'fangZhi': '放置', 'tower': '塔防', 'fight': '格斗',
       'pzzle': '解谜', 'strategy': '策略', 'rolePlay': '角色扮演', 'adventure': '冒险',
       'rogueLike': 'Roguelike', 'card': '卡牌', 'speed': '竞速', 'yangCheng': '养成',
       'plot': '剧情', 'mystery': '悬疑', 'Arcade': '街机', 'desktop': '桌面', 'party': '派对',
       'music': '音乐', 'sport': '体育', 'asymmetric': '非对称', 'cooperation': '合作',
       'moba': 'MOBA', 'dress': '换装', 'Puzzle': '解谜', 'Casual': '休闲'}
ENG = {'h5': 'H5', 'godot': 'Godot', 'unity': 'Unity'}

HTML = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#131218">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<title>创游世界 · 游戏库</title>
<style>
:root{--p:#5B4DFF;--p2:#C6B8FF;--bg:#131218;--s1:#1B1A21;--s2:#232130;--s3:#2B2837;
--t:#E8E2F0;--t2:#C7C2D4;--t3:#8F8CA0;--ok:#7EDBDC;--warn:#FFB877;--line:rgba(255,255,255,.08);
--ease:cubic-bezier(.34,1.35,.4,1)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg);color:var(--t);font-family:-apple-system,'Segoe UI','Noto Sans SC',system-ui,sans-serif;
font-size:14px;line-height:20px;padding-bottom:env(safe-area-inset-bottom)}
header{position:sticky;top:0;z-index:20;padding:calc(env(safe-area-inset-top) + 12px) 14px 10px;
background:rgba(19,18,24,.86);backdrop-filter:blur(18px);border-bottom:1px solid var(--line)}
h1{margin:0 0 2px;font-size:19px;font-weight:750;letter-spacing:-.4px}
h1 em{font-style:normal;color:var(--p2)}
.sub{color:var(--t3);font-size:11.5px}
.search{margin-top:10px;display:flex;align-items:center;gap:8px;height:44px;padding:0 14px;
border-radius:22px;background:var(--s2)}
.search input{flex:1;border:0;background:transparent;outline:none;color:inherit;font:inherit;font-size:15px}
.search input::placeholder{color:var(--t3)}
.search svg{fill:var(--t3);flex:none}
#refresh{position:absolute;right:14px;top:calc(env(safe-area-inset-top) + 12px);width:34px;height:34px;
border:0;border-radius:17px;background:var(--s2);color:var(--t2);font-size:17px;line-height:1}
#refresh.busy{animation:spin 1s linear infinite;color:var(--p2)}
@keyframes spin{to{transform:rotate(360deg)}}
.badge.dead{background:rgba(196,43,28,.22);color:#FF99A4}
.acts a.play.off{background:var(--s3);color:var(--t3)}
.badge.unknown{background:rgba(255,255,255,.10);color:var(--t2)}
.chips{display:flex;gap:8px;overflow-x:auto;padding:10px 14px 4px;scrollbar-width:none}
.chips::-webkit-scrollbar{display:none}
.chip{flex:none;height:34px;padding:0 14px;border:0;border-radius:17px;background:var(--s2);color:var(--t2);
font:inherit;font-size:12.5px;font-weight:600;white-space:nowrap}
.chip[on]{background:var(--p2);color:#1F1060}
.list{padding:10px 12px 24px;display:flex;flex-direction:column;gap:9px}
.card{display:flex;gap:11px;padding:11px;border-radius:18px;background:var(--s1);border:1px solid var(--line)}
.card:active{background:var(--s2)}
.thumb{width:62px;height:62px;flex:none;border-radius:14px;overflow:hidden;background:var(--s3);
display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700;color:var(--p2)}
.thumb img{width:100%;height:100%;object-fit:cover}
.body{flex:1;min-width:0}
.tt{font-size:14.5px;font-weight:650;line-height:19px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.meta{margin-top:4px;font-size:11.5px;color:var(--t3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.badge{display:inline-block;padding:1px 7px;border-radius:8px;font-size:10.5px;font-weight:700;margin-right:5px}
.badge.plain{background:rgba(0,160,165,.18);color:var(--ok)}
.badge.packed{background:rgba(255,168,90,.16);color:var(--warn)}
.acts{display:flex;gap:6px;margin-top:8px}
.acts a,.acts button{flex:1;height:32px;display:flex;align-items:center;justify-content:center;border:0;
border-radius:12px;font:inherit;font-size:12.5px;font-weight:700;text-decoration:none;background:var(--s3);color:var(--t)}
.acts a.play{background:var(--p2);color:#1F1060}
.acts button{border:0}
.more{display:block;width:calc(100% - 28px);margin:6px auto 0;height:44px;border:0;border-radius:16px;
background:var(--s2);color:var(--t2);font:inherit;font-weight:650}
.sheet{position:fixed;inset:0;background:rgba(0,0,0,.6);display:none;z-index:50}
.sheet.on{display:block}
.sheet .box{position:absolute;left:0;right:0;bottom:0;background:var(--s1);border-radius:22px 22px 0 0;
padding:18px 16px calc(18px + env(safe-area-inset-bottom))}
.sheet h3{margin:0 0 4px;font-size:16px}
.sheet p{margin:0 0 14px;color:var(--t3);font-size:12px;word-break:break-all}
.sheet a,.sheet button{width:100%;display:flex;align-items:center;justify-content:center;height:46px;margin-bottom:8px;
border:0;border-radius:14px;background:var(--s2);color:var(--t);font:inherit;font-size:14px;font-weight:650;text-decoration:none}
.sheet a.p{background:var(--p2);color:#1F1060}
.toast{position:fixed;left:50%;bottom:30px;transform:translate(-50%,10px);background:#2C2937;color:#F6EFFA;
padding:10px 16px;border-radius:12px;font-size:12.5px;opacity:0;transition:.2s;z-index:80;pointer-events:none}
.toast.on{opacity:1;transform:translate(-50%,0)}
.empty{padding:50px 20px;text-align:center;color:var(--t3);font-size:13px}
</style></head><body>

<header>
  <h1>创游世界 <em>游戏库</em></h1>
  <div class="sub" id="sub">加载中…</div>
  <button id="refresh" aria-label="更新数据" title="更新数据">⟳</button>
  <label class="search">
    <svg width="18" height="18" viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27A6.5 6.5 0 1 0 9.5 16c1.6 0 3.1-.6 4.2-1.6l.3.3v.8l5 5 1.4-1.4-5-5Zm-6 0A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14Z"/></svg>
    <input id="q" placeholder="搜游戏、作者、ID" autocomplete="off" enterkeyhint="search">
  </label>
</header>

<div class="chips" id="chips">
  <button class="chip" data-f="play" on>可试玩</button>
  <button class="chip" data-f="all">全部</button>
  <button class="chip" data-f="fav">我的收藏</button>
</div>

<div class="list" id="list"></div>
<button class="more" id="more" hidden>加载更多</button>

<div class="sheet" id="sheet"><div class="box">
  <h3 id="sTitle"></h3>
  <p id="sMeta"></p>
  <a class="p" id="sPlay" href="#">▶ 直接试玩</a>
  <a id="sBuild" href="#">构建目录（逐文件）</a>
  <a id="sZip" href="#">下载整包 ZIP</a>
  <button id="sCopy">复制三个链接</button>
  <button id="sFav">☆ 收藏 / 取消收藏</button>
</div></div>
<div class="toast" id="toast"></div>

<script>
let DATA=[];
(async()=>{
  const bin=atob("__PAYLOAD__");
  const u8=new Uint8Array(bin.length);
  for(let i=0;i<bin.length;i++)u8[i]=bin.charCodeAt(i);
  try{
    const st=new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'));
    DATA=await new Response(st).json();
  }catch(e){
    DATA=JSON.parse(new TextDecoder().decode(u8));
  }
  apply();
})();
const CAT=__CAT__, ENG=__ENG__;
const PAGE=60;
let filter='play', q='', shown=0, cur=[], active=null;
const $=id=>document.getElementById(id);
const fB=b=>b>=1e9?(b/1e9).toFixed(2)+' GB':b>=1e6?(b/1e6).toFixed(1)+' MB':(b/1e3).toFixed(0)+' KB';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const favs=new Set(JSON.parse(localStorage.getItem('bg-fav')||'[]'));

function toast(m){const t=$('toast');t.textContent=m;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('on'),1600);}
function saveFav(){localStorage.setItem('bg-fav',JSON.stringify([...favs]));}

window.__setData=function(list){
  if(!Array.isArray(list)||!list.length)return 0;
  const m=new Map(DATA.map(r=>[r[0],r]));
  let fresh=0;
  for(const n of list){
    const o=m.get(n[0]);
    if(o){
      if(o[6]&&o[6]!=='unknown')n[6]=o[6];   // 保留已探测的可读性
      if(o[7])n[7]=o[7];                      // 保留文件数
      if(o[8])n[8]=o[8];                      // 保留解压体积
    }else{fresh++;}
    m.set(n[0],n);
  }
  DATA=[...m.values()].sort((a,b)=>b[8]-a[8]);
  localStorage.setItem('bg-synced',Date.now());
  apply();
  return fresh;
};
window.__syncState=function(ok,msg){
  $('refresh').classList.toggle('busy',false);
  if(!ok){toast(msg||'更新失败，检查网络');return;}
  const t=localStorage.getItem('bg-synced');
  $('sub').textContent+=' · 已同步';
  toast(msg||'数据已更新');
};

function apply(){
  const k=q.trim().toLowerCase();
  cur=DATA.filter(r=>{
    if(filter==='play'&&r[15]!==1)return false;
    if(filter==='plain'&&r[6]!=='plain')return false;
    if(filter==='packed'&&r[6]!=='packed')return false;
    if(filter==='fav'&&!favs.has(r[0]))return false;
    if(!k)return true;
    return (r[1]+' '+r[2]+' '+r[0]+' '+r[14]).toLowerCase().includes(k);
  });
  shown=0;$('list').innerHTML='';
  $('sub').textContent=cur.length.toLocaleString()+' / '+DATA.length.toLocaleString()+' 局 · 快照 __DATE__';
  render();
}

function render(){
  const end=Math.min(shown+PAGE,cur.length),buf=[];
  for(let i=shown;i<end;i++){
    const r=cur[i], st=r[6], dead=r[15]===0;
    const cover=r[13]?`<img loading="lazy" src="${esc(r[13])}" alt="">`:esc((r[1]||'?').slice(0,1));
    buf.push(`<div class="card" data-i="${i}">
      <div class="thumb">${cover}</div>
      <div class="body">
        <div class="tt">${favs.has(r[0])?'★ ':''}${esc(r[1]||'未命名')}</div>
        <div class="meta"><span class="badge ${dead?'dead':st}">${dead?'已失效':st==='plain'?'明文':st==='packed'?'打包':'新增'}</span>${esc(r[2]||'未知')} · ${esc(CAT[r[3]]||r[3]||'其他')}${r[7]?` · ${r[7]} 文件`:''} · ${fB(r[8])}</div>
        <div class="acts">
          <a class="play ${dead?'off':''}" href="${esc(dead?'#':r[10]||'#')}" target="_blank" rel="noreferrer">${dead?'不可玩':'试玩'}</a>
          <button data-act="more">更多</button>
        </div>
      </div></div>`);
  }
  if(!cur.length)$('list').innerHTML='<div class="empty">没有匹配的游戏</div>';
  else $('list').insertAdjacentHTML('beforeend',buf.join(''));
  shown=end;
  const rest=cur.length-shown;
  $('more').hidden=rest<=0;
  $('more').textContent='加载更多 · 还剩 '+rest.toLocaleString()+' 局';
}

function openSheet(r){
  active=r;
  $('sTitle').textContent=r[1]||'未命名';
  $('sMeta').textContent=`${r[2]||'未知作者'} · ${r[0]} · ${r[7]} 个文件 · ${fB(r[8])}`;
  $('sPlay').href=r[15]===0?'#':(r[10]||'#');
  $('sPlay').textContent=r[15]===0?'✕ 该局已无法进入':'▶ 直接试玩';
  $('sBuild').href=r[11]||'#';
  $('sZip').href=r[12]||'#';
  $('sFav').textContent=favs.has(r[0])?'★ 取消收藏':'☆ 收藏';
  $('sheet').classList.add('on');
}

/* 试玩：URL 里带 bundleVersion 的走 App 内全屏，构建目录与 ZIP 仍交给系统 */
document.addEventListener('click',e=>{
  const a=e.target.closest('a[href]'); if(!a)return;
  const href=a.getAttribute('href')||'';
  if(!/^https?:/.test(href))return;
  const isPlay=/\?[^#]*bundleVersion=/.test(href);
  if(isPlay&&window.Android&&Android.play){e.preventDefault();Android.play(href);}
},true);

function playRecord(r){
  if(!r)return;
  if(r[10]){
    if(window.Android&&Android.play){Android.play(r[10]);}
    else{window.open(r[10],'_blank');}
  }else{toast('这局没有试玩地址');openSheet(r);}
}
$('list').addEventListener('click',e=>{
  const a=e.target.closest('a'); if(a) return;
  const card=e.target.closest('.card'); if(!card)return;
  const r=cur[+card.dataset.i];
  if(e.target.closest('[data-act]')){openSheet(r);return;}
  playRecord(r);   // 点卡片任意位置 → 直接开玩
});
$('sheet').addEventListener('click',e=>{if(e.target.id==='sheet')$('sheet').classList.remove('on');});
$('sCopy').addEventListener('click',()=>{
  const r=active; if(!r)return;
  const txt=`${r[1]}\n试玩 ${r[10]}\n构建 ${r[11]}\n整包 ${r[12]}`;
  const fallback=()=>{const ta=document.createElement('textarea');ta.value=txt;ta.style.position='fixed';ta.style.opacity='0';
    document.body.appendChild(ta);ta.select();try{document.execCommand('copy');toast('已复制三个链接');}catch(e){toast('复制失败，长按链接手动复制');}ta.remove();};
  if(navigator.clipboard&&window.isSecureContext!==false){navigator.clipboard.writeText(txt).then(()=>toast('已复制三个链接'),fallback);}else{fallback();}
});
$('sFav').addEventListener('click',()=>{
  const id=active[0];
  favs.has(id)?favs.delete(id):favs.add(id);
  saveFav();$('sFav').textContent=favs.has(id)?'★ 取消收藏':'☆ 收藏';
  toast(favs.has(id)?'已收藏':'已取消');apply();$('sheet').classList.remove('on');
});
$('chips').addEventListener('click',e=>{
  const c=e.target.closest('.chip');if(!c)return;
  filter=c.dataset.f;
  [...$('chips').children].forEach(x=>x.toggleAttribute('on',x===c));
  apply();
});
$('q').addEventListener('input',e=>{clearTimeout(window._t);window._t=setTimeout(()=>{q=e.target.value;apply();},160);});
$('more').addEventListener('click',render);
$('refresh').addEventListener('click',()=>{
  if(window.Android&&Android.refresh){$('refresh').classList.add('busy');toast('正在拉取最新目录…');Android.refresh();}
  else{toast('这个按钮在 App 里才有效');}
});
</script></body></html>"""

html = (HTML.replace('__PAYLOAD__', payload)
        .replace('__CAT__', json.dumps(CAT, ensure_ascii=False))
        .replace('__ENG__', json.dumps(ENG, ensure_ascii=False))
        .replace('__DATE__', DATE_TAG))
open('out/创游世界-APP.html', 'w', encoding='utf-8').write(html)
print('games', len(recs), 'html MB', round(len(html) / 1048576, 2))
