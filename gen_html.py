import datetime as _dt
DATE_TAG = _dt.date.today().strftime("%Y-%m-%d")
import json, collections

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

# 剔除名单：用户自己账号的作品不进镜像（配置见 data/exclude_authors.json）
_EX_PATH = 'data/exclude_authors.json'
_EX_ROLES, _EX_NAMES = set(), set()
if __import__('os').path.exists(_EX_PATH):
    _ex = json.load(open(_EX_PATH, encoding='utf-8'))
    _EX_ROLES = {str(x) for x in _ex.get('roles', [])}
    _EX_NAMES = {str(x).strip() for x in _ex.get('names', []) if str(x).strip()}

def _excluded(g):
    return (str(g.get('authorRoleId') or '') in _EX_ROLES) or ((g.get('authorName') or '').strip() in _EX_NAMES)

_before = len(games)
games = [g for g in games if not _excluded(g)]
print('剔除自有作品 %d 条，剩 %d 条' % (_before - len(games), len(games)))

_pk = set()
for _h, _fs in bf.items():
    if any(f['path'].endswith(('.pck', '.unityweb', '.data')) for f in _fs):
        _pk.add(_h)
stat = {}
for _g in games:
    _h = (_g.get('buildPrefix') or '').split('/')[-1]
    stat[_g['id']] = 'packed' if _h in _pk else 'plain'


CAT = {'action':'动作','leisure':'休闲','other':'其他','shoot':'射击','simulation':'模拟','sandBox':'沙盒','survival':'生存','fangZhi':'放置','tower':'塔防','fight':'格斗','pzzle':'解谜','strategy':'策略','rolePlay':'角色扮演','adventure':'冒险','rogueLike':'Roguelike','card':'卡牌','speed':'竞速','yangCheng':'养成','plot':'剧情','mystery':'悬疑','Arcade':'街机','desktop':'桌面','party':'派对','music':'音乐','sport':'体育','asymmetric':'非对称','cooperation':'合作','moba':'MOBA','dress':'换装','Puzzle':'解谜','Casual':'休闲'}
ENG = {'h5':'H5','godot':'Godot','unity':'Unity'}
ST = {'plain':'明文','packed':'可解包','enc':'疑似加密'}

recs = []
for g in games:
    h = (g.get('buildPrefix') or '').split('/')[-1]
    files = [f for f in bf.get(h, []) if not f['path'].endswith('/')]
    recs.append([
        g['id'], clean_title(g.get('title'), g.get('id')), g.get('authorName') or '',
        g.get('category') or '', g.get('engine') or '', g.get('orientation') or '',
        (g.get('tagline') or '')[:90], (g.get('desc') or '')[:160],
        g.get('coverUrl') or '', g.get('coverPalette') or '',
        g.get('playUrl') or '',
        (f"https://builda-godot-play.poni.fun/cysj2/release/builds/{h}/" if h else ''),
        (g.get('bundleUrl') or (f"https://builda-godot-play.poni.fun/cysj2/release/bundles/{h}.zip" if h else '')),
        len(files), sum(f['bytes'] for f in files),
        1 if g.get('featured') else 0, g.get('versionNo') or 0,
        stat.get(g['id'], 'plain'), 0,
    ])

# 已下架但入口还活着的，单独归档后并入列表（第 19 列为 1）
_ret_path = 'data/retired.json'
import os as _os
if _os.path.exists(_ret_path):
    _ret = json.load(open(_ret_path))
    for _g in _ret.get('items', []):
        if not _g.get('_alive'):
            continue
        if _excluded(_g):
            continue
        _h = (_g.get('buildPrefix') or '').split('/')[-1]
        _files = [f for f in bf.get(_h, []) if not f['path'].endswith('/')]
        recs.append([
            _g['id'], clean_title(_g.get('title'), _g.get('id')), _g.get('authorName') or '',
            _g.get('category') or '', _g.get('engine') or '', _g.get('orientation') or '',
            (_g.get('tagline') or '')[:90], (_g.get('desc') or '')[:160],
            _g.get('coverUrl') or '', _g.get('coverPalette') or '',
            _g.get('playUrl') or '',
            (f"https://builda-godot-play.poni.fun/cysj2/release/builds/{_h}/" if _h else ''),
            (_g.get('bundleUrl') or (f"https://builda-godot-play.poni.fun/cysj2/release/bundles/{_h}.zip" if _h else '')),
            len(_files), sum(f['bytes'] for f in _files),
            0, _g.get('versionNo') or 0,
            'packed' if _h in _pk else 'plain', 1,
        ])

seen, tot_files, tot_bytes = set(), 0, 0
for r in recs:
    key = r[11] or r[0]
    if key in seen:
        continue
    seen.add(key); tot_files += r[13]; tot_bytes += r[14]

RETIRED_N = sum(1 for r in recs if r[18])
cnt = collections.Counter(r[17] for r in recs)
cats = collections.Counter(r[3] for r in recs)
engs = collections.Counter(r[4] for r in recs)
cat_opts = ''.join(f'<option value="{k}">{CAT.get(k,k)} ({v})</option>' for k, v in cats.most_common())
eng_opts = ''.join(f'<option value="{k}">{ENG.get(k,k)} ({v})</option>' for k, v in engs.most_common())

data = json.dumps(recs, ensure_ascii=False, separators=(',', ':'))
LIVEJS = sum(1 for r in recs if not r[18])
CATJS = json.dumps(CAT, ensure_ascii=False)
ENGJS = json.dumps(ENG, ensure_ascii=False)

TPL = r"""<!doctype html>
<html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#131218">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="游戏库">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<meta name="lib-exp" content="">
<meta name="lib-sig" content="">
<meta name="lib-lock" content="">
<meta name="lib-mark" content="">
<meta name="lib-collect" content="">
<meta name="lib-owner" content="729594565@qq.com">
<title>创游世界游戏库 · __TOTAL__ 局 · 可读性盘点</title>
<style>
:root{
  --p:#5B4DFF; --on-p:#FFFFFF; --p-c:#E7E1FF; --on-p-c:#18006E;
  --s:#00696D; --on-s:#FFFFFF; --s-c:#B6F0F1; --on-s-c:#002021;
  --t:#8B4A00; --on-t:#FFFFFF; --t-c:#FFDCC0; --on-t-c:#2D1600;
  --e:#B3261E; --e-c:#FFDAD5; --on-e-c:#410E0B;
  --surface:#FBF8FF; --surf-low:#F4F0FB; --surf-c:#EDE9F6; --surf-high:#E6E1F1;
  --on-surface:#191A21; --on-var:#464650; --outline:#777684;
  --row:var(--surf-low); --row-hover:var(--surf-c);
  --blob-1:#F5F1FF; --blob-2:#FFEAD9; --blob-3:#DDF7F7; --glass:rgba(251,248,255,.86);
  --blob-1:color-mix(in srgb, var(--p-c) 92%, white);
  --blob-2:color-mix(in srgb, var(--t-c) 80%, white);
  --blob-3:color-mix(in srgb, var(--s-c) 70%, white);
  --glass:color-mix(in srgb, var(--surface) 86%, transparent);
  --thumb:var(--p-c);
  --sp-s:12px; --sp-m:16px; --sp-l:24px;
  --r-s:12px; --r-m:18px; --r-l:26px; --r-xl:34px; --r-full:999px;
  --ease-spring:cubic-bezier(.34,1.35,.4,1);
  --ease-emph:cubic-bezier(.2,0,0,1);
  --elev-1:0 2px 6px rgba(0,0,0,.20),0 1px 2px rgba(0,0,0,.14);
  --elev-2:0 8px 22px rgba(0,0,0,.34),0 2px 6px rgba(0,0,0,.20);
  --elev-3:0 16px 40px rgba(0,0,0,.48);
}
html[data-theme="dark"]{
  --p:#C6B8FF; --on-p:#2A1A70; --p-c:#3F2E8F; --on-p-c:#E8DEFF;
  --s:#7EDBDC; --on-s:#00363A; --s-c:#00524F; --on-s-c:#A3F1F0;
  --t:#FFB877; --on-t:#4A2500; --t-c:#6A3B00; --on-t-c:#FFDCC0;
  --e:#FFB4AB; --on-e:#690005; --e-c:#93000A; --on-e-c:#FFDAD6;
  --surface:#131218; --surf-low:#1B1A21; --surf-c:#232130; --surf-high:#2B2837;
  --on-surface:#E8E2F0; --on-var:#C7C2D4; --outline:#918FA0;
  --row:#1A1920; --row-hover:#24222E;
  --blob-1:rgba(91,77,255,.30);
  --blob-2:rgba(255,168,90,.18);
  --blob-3:rgba(0,160,165,.20);
  --glass:rgba(22,21,28,.78);
  --thumb:#2A2735;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%;text-size-adjust:100%;overflow-x:clip}
body{
  margin:0;padding-top:env(safe-area-inset-top);padding-right:env(safe-area-inset-right);padding-bottom:env(safe-area-inset-bottom);padding-left:env(safe-area-inset-left);background:var(--surface);color:var(--on-surface);
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans SC','Microsoft YaHei','PingFang SC',sans-serif;
  font-size:14.5px;line-height:21px;letter-spacing:.1px;
  -webkit-font-smoothing:antialiased;
  transition:background .35s var(--ease-emph),color .35s var(--ease-emph);
}

.hero{position:relative;overflow:hidden;padding:40px 28px 26px;
  background:
    radial-gradient(120% 90% at 6% -10%, var(--blob-1) 0%, transparent 58%),
    radial-gradient(80% 80% at 96% 0%, var(--blob-2) 0%, transparent 62%),
    radial-gradient(70% 70% at 70% 120%, var(--blob-3) 0%, transparent 60%),
    var(--surface);
}
.hero::before{content:"";position:absolute;right:-110px;top:-150px;width:460px;height:460px;pointer-events:none;
  border-radius:50%;background:radial-gradient(circle at 35% 35%, rgba(91,77,255,.26), transparent 68%);
  background:radial-gradient(circle at 35% 35%, color-mix(in srgb,var(--p) 26%, transparent), transparent 68%);
  filter:blur(36px);opacity:.75}
.hero::after{content:"";position:absolute;right:150px;top:-70px;width:210px;height:210px;pointer-events:none;
  border-radius:46% 54% 60% 40% / 50% 42% 58% 50%;
  background:linear-gradient(150deg, rgba(255,220,192,.88), rgba(182,240,241,.78));
  background:linear-gradient(150deg, color-mix(in srgb, var(--t-c) 88%, transparent), color-mix(in srgb, var(--s-c) 78%, transparent));
  filter:blur(26px);opacity:.55;transform:rotate(-12deg)}
.hero h1,.hero .sub{position:relative;z-index:1}
.hero h1{margin:0;font-size:32px;font-size:clamp(30px,3.4vw,42px);line-height:1.06;font-weight:780;letter-spacing:-1.2px}
.hero h1 em{font-style:normal;color:var(--p)}
.hero .sub{margin:10px 0 0;max-width:820px;font-size:13.5px;line-height:20px;color:var(--on-var);font-weight:450}

.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:0 28px 20px}
.stat{padding:16px 18px 14px;border-radius:var(--r-l);background:var(--surf-low);
  transition:transform .35s var(--ease-spring),background .3s}
.stat:hover{transform:translateY(-2px);background:var(--surf-c)}
.stat:nth-child(1){background:var(--p-c);border-radius:var(--r-xl) var(--r-l) var(--r-l) var(--r-s)}
.stat:nth-child(2){background:var(--s-c);border-radius:var(--r-l) var(--r-xl) var(--r-s) var(--r-l)}
.stat:nth-child(3){background:var(--surf-c);border-radius:var(--r-l) var(--r-s) var(--r-xl) var(--r-l)}
.stat:nth-child(4){background:var(--t-c);border-radius:var(--r-s) var(--r-l) var(--r-l) var(--r-xl)}
.stat b{display:block;font-size:26px;font-size:clamp(24px,2.4vw,32px);line-height:1.05;font-weight:800;letter-spacing:-1px}
.stat:nth-child(1) b{color:var(--on-p-c)} .stat:nth-child(2) b{color:var(--on-s-c)}
.stat:nth-child(3) b{color:var(--on-surface)} .stat:nth-child(4) b{color:var(--on-t-c)}
.stat span{display:block;margin-top:4px;font-size:12px;font-weight:550;opacity:.78}

.toolbar{position:sticky;top:12px;top:calc(12px + env(safe-area-inset-top));z-index:40;margin:0 20px 10px;
  display:flex;gap:10px;align-items:center;flex-wrap:wrap;
  padding:10px 12px;border-radius:var(--r-xl);
  background:var(--glass);-webkit-backdrop-filter:blur(18px) saturate(1.3);backdrop-filter:blur(18px) saturate(1.3);
  box-shadow:var(--elev-1);transition:box-shadow .3s var(--ease-emph)}
.toolbar.stuck{box-shadow:var(--elev-2)}
.field{display:flex;align-items:center;gap:10px;flex:1 1 240px;min-width:0;
  height:48px;padding:0 18px;border-radius:var(--r-full);background:var(--surf-high);
  transition:background .2s,box-shadow .2s}
.field:focus-within{background:var(--surf-c);box-shadow:inset 0 0 0 2px var(--p)}
.field svg{flex:none;fill:var(--on-var)}
.field input{width:100%;height:100%;border:0;background:transparent;outline:none;font:inherit;font-weight:450;color:inherit}
.field input::placeholder{color:var(--on-var);opacity:.75}

.select{position:relative;display:inline-flex;flex:none}
.select select{-webkit-appearance:none;appearance:none;border:0;height:44px;padding:0 40px 0 16px;
  border-radius:14px;background:var(--surf-high);color:var(--on-surface);
  font:inherit;font-size:13px;font-weight:600;cursor:pointer;
  transition:background .2s,transform .25s var(--ease-spring)}
.select select:hover{background:var(--surf-c)}
.select select:active{transform:scale(.97)}
.select select:focus-visible{outline:2px solid var(--p);outline-offset:2px}
html[data-theme="dark"] .select select option{background:#232130;color:#E8E2F0}
.select::after{content:"";position:absolute;right:16px;top:50%;width:7px;height:7px;
  border-right:2px solid var(--on-var);border-bottom:2px solid var(--on-var);
  transform:translateY(-72%) rotate(45deg);pointer-events:none;border-radius:1px}
.count{font-size:12.5px;font-weight:550;color:var(--on-var);white-space:nowrap;padding-left:4px}

.icon-btn{flex:none;width:44px;height:44px;border:0;border-radius:var(--r-full);
  display:inline-flex;align-items:center;justify-content:center;cursor:pointer;
  background:var(--surf-high);color:var(--on-surface);
  transition:transform .3s var(--ease-spring),background .2s}
.icon-btn:hover{background:var(--surf-c)}
.icon-btn:active{transform:scale(.92) rotate(-12deg)}
.icon-btn svg{fill:currentColor}
html[data-theme="dark"] .icon-btn .i-sun{display:block} html[data-theme="dark"] .icon-btn .i-moon{display:none}
html[data-theme="light"] .icon-btn .i-sun{display:none} html[data-theme="light"] .icon-btn .i-moon{display:block}

.chips{display:flex;gap:8px;flex-wrap:wrap;padding:2px 24px 10px;align-items:center}
.chip{height:38px;padding:0 16px;border:0;border-radius:var(--r-s);cursor:pointer;
  background:transparent;color:var(--on-var);font:inherit;font-size:13px;font-weight:600;
  display:inline-flex;align-items:center;gap:8px;
  transition:background .2s,color .2s,transform .25s var(--ease-spring)}
.chip:hover{background:var(--surf-c)}
.chip:active{transform:scale(.96)}
.chip[aria-pressed="true"]{background:var(--p-c);color:var(--on-p-c)}
.chip .n{font-size:11.5px;font-weight:700;opacity:.7}
.chips .hint{font-size:12px;color:var(--outline);font-weight:450;margin-left:auto}

.list{display:flex;flex-direction:column;gap:10px;padding:6px 24px 8px}
.row{display:flex;gap:16px;align-items:flex-start;padding:14px;
  border-radius:var(--r-l);background:var(--row);
  transition:background .2s,box-shadow .3s var(--ease-emph),transform .35s var(--ease-spring)}
.row:hover{background:var(--row-hover);box-shadow:var(--elev-2);transform:translateY(-2px)}
.thumb{width:84px;height:84px;flex:none;border-radius:22px;overflow:hidden;
  background:var(--thumb);display:flex;align-items:center;justify-content:center;
  font-size:26px;font-weight:750;color:var(--on-p-c);letter-spacing:-1px}
html[data-theme="dark"] .thumb{color:var(--p)}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.main{flex:1;min-width:0;padding-top:1px}
.title{font-size:16.5px;line-height:23px;font-weight:700;letter-spacing:-.2px}
.title a{color:inherit;text-decoration:none}
.title a:hover{color:var(--p);text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px}
.meta{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px;font-size:12px;color:var(--on-var);font-weight:500}
.pill{display:inline-flex;align-items:center;gap:5px;height:26px;padding:0 11px;border-radius:var(--r-full);
  background:var(--surf-high);font-size:12px;font-weight:600;color:var(--on-var)}
.pill.cat{background:var(--p-c);color:var(--on-p-c)}
.pill.eng{background:var(--s-c);color:var(--on-s-c)}
.pill.plain{background:var(--t-c);color:var(--on-t-c)}
.pill.packed{background:var(--s-c);color:var(--on-s-c)}
.pill.enc{background:var(--e-c);color:var(--on-e-c)}
.pill .dot{width:6px;height:6px;border-radius:50%;background:currentColor;opacity:.85}
.id{font-family:'Roboto Mono',ui-monospace,Menlo,monospace;font-size:11px;color:var(--outline);letter-spacing:0}
.desc{margin-top:7px;font-size:13px;line-height:19px;color:var(--on-var);font-weight:400;
  overflow:hidden;display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical}

.acts{width:200px;flex:none;display:flex;flex-direction:column;gap:8px;padding-top:2px}
.btns{display:flex;gap:8px}
.btn{display:inline-flex;align-items:center;justify-content:center;height:44px;padding:0 18px;
  border:0;border-radius:var(--r-full);font:inherit;font-size:14px;font-weight:650;letter-spacing:.1px;
  text-decoration:none;cursor:pointer;white-space:nowrap;
  transition:transform .28s var(--ease-spring),box-shadow .25s,background .2s,filter .2s}
.btn:active{transform:scale(.955)}
.btn.filled{flex:1;background:var(--p);color:var(--on-p);box-shadow:var(--elev-1)}
.btn.filled:hover{box-shadow:var(--elev-2);filter:brightness(1.06)}
.btn.tonal{flex:1;background:var(--s-c);color:var(--on-s-c)}
.btn.tonal:hover{background:var(--s-c);background:color-mix(in srgb,var(--s-c) 84%, var(--s));box-shadow:var(--elev-1)}
.btn.text{height:38px;width:100%;background:transparent;color:var(--p);font-size:12.5px;font-weight:600}
.btn.text:hover{background:rgba(91,77,255,.14);background:color-mix(in srgb,var(--p) 14%, transparent)}

.fab{display:flex;align-items:center;gap:10px;margin:20px auto 12px;padding:0 26px;height:56px;
  border:0;border-radius:var(--r-full);background:var(--p-c);color:var(--on-p-c);
  font:inherit;font-size:14.5px;font-weight:700;cursor:pointer;box-shadow:var(--elev-1);
  transition:transform .3s var(--ease-spring),box-shadow .25s}
.fab:hover{box-shadow:var(--elev-2);transform:translateY(-2px)}
.fab:active{transform:scale(.97)}
.fab svg{fill:currentColor}
.fab[hidden]{display:none}

footer{margin:18px 24px 40px;padding:18px 20px;border-radius:var(--r-l);
  background:var(--surf-low);color:var(--on-var);font-size:12.5px;line-height:19px;font-weight:450}
footer b{color:var(--on-surface);font-weight:650}
footer code{font-family:'Roboto Mono',ui-monospace,monospace;font-size:11.5px;
  background:var(--surf-high);padding:1px 6px;border-radius:6px}

.empty{margin:40px auto;padding:28px 24px;border-radius:var(--r-l);background:var(--surf-low);color:var(--on-var);text-align:center;font-size:13.5px;font-weight:500;max-width:420px}
.player{position:fixed;top:0;right:0;bottom:0;left:0;z-index:120;display:none;flex-direction:column;background:#0B0B10}
.player.on{display:flex}
.player .bar{display:flex;align-items:center;gap:12px;padding:10px 14px;background:#16151C;color:#E8E2F0;flex:none}
.player .bar .nm{font-size:14px;font-weight:650;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0}
.player .bar button{height:40px;padding:0 18px;border:0;border-radius:999px;background:#C6B8FF;color:#2A1A70;font:inherit;font-weight:700;cursor:pointer}
.player .bar a{color:#C6B8FF;font-size:13px;text-decoration:none;white-space:nowrap}
.player iframe{flex:1;width:100%;border:0;background:#000}
.player .tip{position:absolute;left:0;right:0;bottom:16px;text-align:center;color:#BDB7CC;font-size:12px;pointer-events:none}
.snackbar{position:fixed;left:50%;bottom:26px;transform:translate(-50%,14px) scale(.96);
  background:#2C2937;color:#F6EFFA;padding:14px 20px;border-radius:var(--r-s);
  font-size:13.5px;font-weight:500;box-shadow:var(--elev-3);
  opacity:0;pointer-events:none;transition:.28s var(--ease-spring);z-index:99}
.snackbar.show{opacity:1;transform:translate(-50%,0) scale(1)}
.copybox{position:fixed;top:0;right:0;bottom:0;left:0;z-index:120;display:none;place-items:center;background:rgba(8,9,14,.62);padding:20px}
.copybox.on{display:grid}
.copybox .card{width:100%;max-width:520px;background:var(--surface);border-radius:var(--r-l,22px);padding:20px;box-shadow:var(--elev-3)}
.copybox h4{margin:0 0 6px;font-size:15px}
.copybox p{margin:0 0 12px;font-size:12.5px;color:var(--on-surface-var)}
.copybox textarea{width:100%;height:74px;resize:none;border-radius:12px;border:1px solid var(--outline);
  background:var(--surface-low);color:var(--on-surface);font:12px/1.5 ui-monospace,monospace;padding:10px}
.copybox .row{display:flex;gap:10px;margin-top:12px;justify-content:flex-end}
.copybox button{padding:10px 16px;border-radius:999px;border:0;font-size:13px;cursor:pointer}
.copybox .ok{background:var(--primary);color:var(--on-primary)}
.copybox .no{background:var(--surface-high);color:var(--on-surface)}

@media (max-width:900px){
  .hero{padding:28px 18px 18px}
  .stats{grid-template-columns:repeat(2,1fr);padding:0 18px 14px}
  .toolbar{margin:0 12px 8px;top:8px;top:calc(8px + env(safe-area-inset-top))}
  .field{flex:1 1 100%}
  .chips{padding:2px 14px 8px}
  .chips .hint{display:none}
  .list{padding:4px 14px}
  .row{flex-wrap:wrap}
  .acts{width:100%}
  .btns .btn{flex:1}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
.pill.retired{background:rgba(196,43,28,.16);color:#FF9BA4}

/* 分享与期限 */
.share-veil{position:fixed;top:0;right:0;bottom:0;left:0;z-index:80;display:none;align-items:center;justify-content:center;
  padding:18px;background:rgba(0,0,0,.52);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.share-veil.on{display:flex}
.share-card{width:min(430px,100%);background:var(--surface);color:var(--on-surface);
  border-radius:var(--r-xl);padding:22px 22px 18px;box-shadow:var(--elev-3);
  border:1px solid rgba(119,118,132,.34);
  border:1px solid color-mix(in srgb,var(--outline) 34%,transparent)}
.share-card h3{margin:0 0 4px;font-size:19px;letter-spacing:.2px}
.share-card p.tip{margin:0 0 16px;font-size:12.5px;line-height:1.6;color:var(--on-var)}
.opts{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:6px}
.opt{font-size:13px;padding:11px 10px;gap:7px}
.opt{display:flex;align-items:center;gap:9px;padding:12px 14px;border-radius:var(--r-m);cursor:pointer;
  background:var(--surf-low);border:1.5px solid transparent;font-size:14px;transition:background .16s,border-color .16s}
.opt:hover{background:var(--surf-c)}
.opt[aria-checked="true"]{border-color:var(--p);background:var(--surf-c);background:color-mix(in srgb,var(--p) 14%,var(--surf-low))}
.opt .rd{width:16px;height:16px;border-radius:50%;border:2px solid var(--outline);flex:0 0 auto;position:relative}
.opt[aria-checked="true"] .rd{border-color:var(--p)}
.opt[aria-checked="true"] .rd::after{content:'';position:absolute;top:3px;right:3px;bottom:3px;left:3px;border-radius:50%;background:var(--p)}
.share-custom{display:flex;align-items:center;gap:8px;margin-top:8px;font-size:13px;color:var(--on-var);flex-wrap:wrap}
.share-custom input{width:74px;padding:9px 12px;border-radius:var(--r-s);border:1.5px solid var(--outline);
  background:var(--surf-low);color:var(--on-surface);font-size:14px;outline:none}
.share-custom select{padding:9px 10px;border-radius:var(--r-s);border:1.5px solid var(--outline);
  background:var(--surf-low);color:var(--on-surface);font-size:14px;outline:none}
.share-custom input:focus,.share-custom select:focus{border-color:var(--p)}
.share-custom .hint2{font-size:11.5px;opacity:.72}
.share-note{margin:14px 0 0;font-size:12px;line-height:1.6;color:var(--on-var);
  background:var(--surf-low);border-radius:var(--r-s);padding:10px 12px}
.share-note b{color:var(--on-surface)}
.share-acts{display:flex;justify-content:flex-end;gap:10px;margin-top:16px}
.share-acts .btn{padding:10px 18px;border-radius:var(--r-full);font-size:14px;cursor:pointer;border:0}
.btn.ghost{background:transparent;color:var(--on-var)}
.btn.ghost:hover{background:var(--surf-c)}
.btn.prime{background:var(--p);color:var(--on-p);font-weight:600}
.btn.prime:hover{box-shadow:var(--elev-2)}

/* 过期 / 篡改锁屏 */
.lock{position:fixed;top:0;right:0;bottom:0;left:0;z-index:120;display:none;flex-direction:column;align-items:center;
  justify-content:center;text-align:center;padding:30px 22px;background:var(--surface);color:var(--on-surface)}
.lock.on{display:flex}
html.plain #unlock{display:none!important}
html.plain #boot-tip{display:none!important}
#boot-tip{position:fixed;left:0;right:0;bottom:0;z-index:99;padding:10px 14px;font:13px/1.6 var(--sans);
  text-align:center;color:#c8ccd6;background:#0f1115;border-top:1px solid #262a33;
  animation:tipOut .8s ease 9s forwards}
@keyframes tipOut{to{opacity:0;visibility:hidden}}
.lock .ic{width:64px;height:64px;border-radius:20px;display:grid;place-items:center;margin-bottom:18px;
  background:rgba(179,38,30,.16);
  background:color-mix(in srgb,var(--e) 16%,transparent);color:var(--e)}
.lock h2{margin:0 0 10px;font-size:22px;letter-spacing:.2px}
.lock p{margin:0 0 6px;font-size:14px;line-height:1.75;color:var(--on-var);max-width:420px}
.lock .mail{display:inline-block;margin:16px 0 4px;padding:11px 20px;border-radius:var(--r-full);
  background:var(--p);color:var(--on-p);font-weight:600;font-size:14px;text-decoration:none}
.lock .sub{margin-top:14px;font-size:12px;color:var(--on-var);color:color-mix(in srgb,var(--on-var) 70%,transparent)}

/* 口令解锁 */
.unlock-pass{display:flex;gap:10px;margin-top:20px;width:min(380px,100%)}
.unlock-pass input{flex:1;padding:12px 16px;border-radius:var(--r-full);border:1.5px solid var(--outline);
  background:var(--surf-low);color:var(--on-surface);font-size:15px;outline:none;letter-spacing:1px}
.unlock-pass input:focus{border-color:var(--p);background:var(--surf-c)}
.unlock-pass button{padding:12px 22px;border-radius:var(--r-full);border:0;background:var(--p);
  color:var(--on-p);font-weight:600;font-size:15px;cursor:pointer}
.unlock-pass button:disabled{opacity:.55;cursor:default}
.unlock-err{margin-top:12px;font-size:13px;color:var(--e);min-height:18px}
.share-pass{width:100%;margin-top:12px;padding:11px 14px;border-radius:var(--r-s);
  border:1.5px solid var(--outline);background:var(--surf-low);color:var(--on-surface);font-size:14px;outline:none}
.share-pass:focus{border-color:var(--p)}
.icon-btn[hidden]{display:none!important}
/* 接收者水印：只出现在分享出去的副本里 */
.wm{position:fixed;top:-30%;right:-30%;bottom:-30%;left:-30%;z-index:60;pointer-events:none;display:grid;
  grid-template-columns:repeat(4,1fr);gap:104px 72px;transform:rotate(-18deg);opacity:.30;
  font-size:16px;font-weight:800;color:var(--on-surface);overflow:hidden;-webkit-user-select:none;user-select:none;
  mix-blend-mode:multiply}
html[data-theme="dark"] .wm{opacity:.26;mix-blend-mode:screen}
.wm i{white-space:nowrap;font-style:normal;letter-spacing:2px;text-shadow:0 0 2px rgba(0,0,0,.35)}
html[data-theme="dark"] .wm i{text-shadow:0 0 3px rgba(255,255,255,.16)}
/* 常驻角标：始终显示，截图也带得走 */
.wmb{position:fixed;right:10px;bottom:calc(10px + env(safe-area-inset-bottom,0px));z-index:61;pointer-events:none;
  font-size:12px;line-height:1.55;letter-spacing:.3px;color:var(--on-surface);opacity:.85;font-weight:600;
  background:rgba(127,127,140,.26);border:1px solid rgba(127,127,140,.45);border-radius:10px;
  padding:6px 10px;max-width:72vw;text-align:right;-webkit-user-select:none;user-select:none;-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px)}

/* iOS Safari：输入控件字号 <16px 聚焦会自动放大页面，仅 iOS 强制 16px */
@supports (-webkit-touch-callout:none){
  .field input,.select select,.unlock-pass input,.share-pass,.share-cust input{font-size:16px !important}
}
</style>
<script id="fflate-lib">__FFLATE__</script>
<script id="libdata">window.__D=__DATA__;</script>
<script>
/* 尽早判定：先于 body 渲染就打上 plain 标记，避免母版闪一下锁屏 */
(function(){
  if(Array.isArray(window.__D)) document.documentElement.classList.add('plain');
})();
</script>
</head>
<body>
<div id="boot-tip">正在解密加载…若长时间空白，说明文件下载不完整，请联系管理者 729594565@qq.com</div>
<div class="lock on" id="unlock" aria-live="polite" style="display:flex">
<!--fail-closed：默认锁上，只有确认数据已在内存时才撤销-->
  <div class="ic"><svg width="30" height="30" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2a5 5 0 0 0-5 5v3H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-1V7a5 5 0 0 0-5-5Zm-3 8V7a3 3 0 0 1 6 0v3H9Zm9 10H6v-6h12v6Z"/></svg></div>
  <h2>这个文件已加密</h2>
  <p>请输入分享者告诉你的口令，才能查看游戏库内容。</p>
  <div class="unlock-pass">
    <input id="passIn" type="password" placeholder="输入口令" autocomplete="off">
    <button id="unlockGo" type="button">解锁</button>
  </div>
  <p class="unlock-err" id="unlockErr"></p>
  <p class="sub">忘记口令请联系管理者 729594565@qq.com 索取</p>
</div>

<div class="hero">
  <h1>创游世界 <em>游戏库</em></h1>
  <p class="sub">__TOTAL__ 局 · 按构建文件的<b>可读性</b>分类：明文 __PLAIN__ 局、打包可解 __PACKED__ 局、加密 __ENC__ 局 · 快照 __DATE__ · 其中 __RETIRED__ 局已下架但仍可玩</p>
</div>

<div class="stats">
  <div class="stat"><b>__TOTAL__</b><span>游戏总数</span></div>
  <div class="stat"><b>__PLAIN__</b><span>明文可直接读</span></div>
  <div class="stat"><b>__PACKED__</b><span>打包 · 可解包</span></div>
  <div class="stat"><b>__ENC__</b><span>加密构建</span></div>
</div>

<div class="toolbar" id="toolbar">
  <label class="field">
    <svg width="20" height="20" viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5Zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14Z"/></svg>
    <input id="q" placeholder="搜游戏名、作者、ID 或简介" autocomplete="off">
  </label>
  <div class="select"><select id="cat"><option value="">全部分类</option>__CATOPTS__</select></div>
  <div class="select"><select id="eng"><option value="">全部引擎</option>__ENGOPTS__</select></div>
  <div class="select"><select id="sort">
    <option value="def">默认排序</option>
    <option value="size">体积 · 大到小</option>
    <option value="files">文件数 · 多到少</option>
    <option value="title">名称 · A→Z</option>
  </select></div>
  <span class="count" id="count"></span>
  <button class="icon-btn" id="theme" title="切换深色 / 浅色" aria-label="切换深色浅色">
    <svg class="i-sun" width="20" height="20" viewBox="0 0 24 24"><path d="M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10Zm0-13a1 1 0 0 1 1 1v1a1 1 0 0 1-2 0V5a1 1 0 0 1 1-1Zm0 15a1 1 0 0 1 1 1v1a1 1 0 0 1-2 0v-1a1 1 0 0 1 1-1ZM4 12a1 1 0 0 1 1-1h1a1 1 0 0 1 0 2H5a1 1 0 0 1-1-1Zm14 0a1 1 0 0 1 1-1h1a1 1 0 0 1 0 2h-1a1 1 0 0 1-1-1ZM6.3 6.3a1 1 0 0 1 1.4 0l.7.7a1 1 0 1 1-1.4 1.4l-.7-.7a1 1 0 0 1 0-1.4Zm9.3 9.3a1 1 0 0 1 1.4 0l.7.7a1 1 0 1 1-1.4 1.4l-.7-.7a1 1 0 0 1 0-1.4Zm1.4-9.3a1 1 0 0 1 0 1.4l-.7.7a1 1 0 1 1-1.4-1.4l.7-.7a1 1 0 0 1 1.4 0ZM7.7 15.6a1 1 0 0 1 0 1.4l-.7.7a1 1 0 1 1-1.4-1.4l.7-.7a1 1 0 0 1 1.4 0Z"/></svg>
    <svg class="i-moon" width="20" height="20" viewBox="0 0 24 24"><path d="M12.3 3a9 9 0 1 0 8.7 11.3 1 1 0 0 0-1.3-1.2 7 7 0 0 1-8.8-8.8A1 1 0 0 0 12.3 3Z"/></svg>
  </button>
  <button class="icon-btn" id="shareBtn" title="分享这个页面" aria-label="分享这个页面">
    <svg width="20" height="20" viewBox="0 0 24 24"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81a3 3 0 1 0-3-3c0 .24.04.47.09.7L8.04 9.81A2.99 2.99 0 0 0 6 9a3 3 0 0 0 0 6c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65a2.92 2.92 0 1 0 2.92-2.92Z"/></svg>
  </button>
</div>

<div class="chips" id="chips">
  <button class="chip" data-st="" aria-pressed="true">全部<span class="n">__TOTAL__</span></button>
  <button class="chip" data-st="plain" aria-pressed="false">未加密 · 明文可读<span class="n">__PLAIN__</span></button>
  <button class="chip" data-st="packed" aria-pressed="false">打包但可解<span class="n">__PACKED__</span></button>
  <button class="chip" data-st="enc" aria-pressed="false">加密<span class="n">__ENC__</span></button>
  <button class="chip" data-st="retired" aria-pressed="false">已下架 · 仍可玩<span class="n">__RETIRED__</span></button>
  <span class="hint">判定依据：构建目录内文件的容器类型与 pck 目录可读性</span>
</div>

<div class="list" id="list"></div>
<button class="fab" id="more" hidden>
  <svg width="20" height="20" viewBox="0 0 24 24"><path d="M12 4v11.17l3.59-3.58L17 13l-5 5-5-5 1.41-1.41L12 15.17V4h0Z"/></svg>
  <span>加载更多</span>
</button>

<footer>
  <b>三种状态的含义</b><br>
  · <b>明文可读</b>：构建目录就是普通网页文件（js / png / mp3 / json），单个文件可直接下载打开，JS 是压缩产物但能格式化回读。<br>
  · <b>打包可解</b>：主逻辑在 Godot 的 <code>.pck</code> 或 Unity 的 <code>.unityweb</code> / <code>.data</code> 里，但目录与数据未加密——pck 可正常解包取 <code>.gdc</code>、<code>.ctex</code>，Unity 包是标准 Gzip / UnityWeb 压缩。<br>
  · <b>加密</b>：全站 3,185 个构建逐个探测 pck 头部与目录、Unity 容器头，<b>没有发现任何加密</b>——397 个 pck 目录全部可读出 <code>.gdc</code> / <code>.tscn</code> 条目，Unity 包全是标准 Gzip / UnityWeb 压缩。仅有 2 个叫 <code>model.pck</code> 的文件其实是 MMD 的 <code>PMX</code> 模型，也不是加密。<br>
  每行入口：<b>试玩</b> = 带 assetsBaseUrl 的播放地址，<b>构建</b> = builds/&lt;hash&gt;/ 原始目录，<b>复制整包 ZIP</b> = bundles/&lt;hash&gt;.zip。<br>
  <br><span style="opacity:.55;font-size:12px">© 2026 假期未知工作室 · 保留所有权利。仅限授权对象使用，禁止复制、转发、二次分发及去除水印。<br>
  游戏名称与封面版权归创游世界平台及各原作者所有。</span>
</footer>

<div class="player" id="player">
  <div class="bar">
    <button id="closePlayer" type="button">← 返回列表</button>
    <span class="nm" id="pName"></span>
    <a id="pOpen" href="#" target="_blank" rel="noreferrer">浏览器打开</a>
  </div>
  <iframe id="pFrame" allow="autoplay; fullscreen; gamepad; microphone; clipboard-write" allowfullscreen></iframe>
</div>
<div class="snackbar" id="snack"></div>
<div class="copybox" id="copyBox" role="dialog" aria-modal="true">
  <div class="card">
    <h4>复制整包 ZIP 地址</h4>
    <p>当前环境不允许自动写入剪贴板，请长按下面的地址全选复制：</p>
    <textarea id="copyUrl" readonly></textarea>
    <div class="row">
      <button class="no" type="button" id="copyClose">关闭</button>
      <button class="ok" type="button" id="copySel">全选</button>
    </div>
  </div>
</div>

<div class="share-veil" id="shareVeil" role="dialog" aria-modal="true" aria-labelledby="shareTitle">
  <div class="share-card">
    <h3 id="shareTitle">分享这个页面</h3>
    <p class="tip">选择有效期，生成一份带期限的副本文件发给对方。</p>
    <div class="opts" id="shareOpts" role="radiogroup" aria-label="有效期">
      <div class="opt" role="radio" aria-checked="false" data-ms="1800000"><i class="rd"></i>30 分钟</div>
      <div class="opt" role="radio" aria-checked="false" data-ms="7200000"><i class="rd"></i>2 小时</div>
      <div class="opt" role="radio" aria-checked="true" data-ms="86400000"><i class="rd"></i>1 天</div>
      <div class="opt" role="radio" aria-checked="false" data-ms="604800000"><i class="rd"></i>7 天</div>
      <div class="opt" role="radio" aria-checked="false" data-ms="2592000000"><i class="rd"></i>30 天</div>
      <div class="opt" role="radio" aria-checked="false" data-ms="0"><i class="rd"></i>长期</div>
    </div>
    <div class="share-custom">
      <span>自定义</span>
      <input id="customNum" type="number" min="1" value="3" inputmode="numeric" aria-label="数值">
      <select id="customUnit" aria-label="单位">
        <option value="60">分钟</option>
        <option value="3600" selected>小时</option>
        <option value="86400">天</option>
      </select>
      <span class="hint2">选这里以自定义为准</span>
    </div>
    <p class="share-note">到期后打开会提示已过期，并引导对方联系管理者 <b>729594565@qq.com</b> 索取最新版本。填了口令，整库数据会被加密，没有口令打不开，改动密文则整份作废。</p>
    <input class="share-pass" id="sharePass" type="text" placeholder="设置访问口令（留空 = 不加密）" autocomplete="off" spellcheck="false">
    <input class="share-pass" id="shareMark" type="text" placeholder="接收者水印（必填），如「张三」或工号" autocomplete="off" spellcheck="false">
    <div class="share-acts">
      <button class="btn ghost" id="shareCancel" type="button">取消</button>
      <button class="btn prime" id="shareGo" type="button">生成分享文件</button>
    </div>
  </div>
</div>

<div class="lock" id="lock" aria-live="polite">
  <div class="ic"><svg width="30" height="30" viewBox="0 0 24 24"><path fill="currentColor" d="M17 9V7a5 5 0 0 0-10 0v2a3 3 0 0 0-3 3v7a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-7a3 3 0 0 0-3-3Zm-8-2a3 3 0 0 1 6 0v2H9V7Zm8 12a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-7a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v7Z"/></svg></div>
  <h2 id="lockTitle">这个文件已过期</h2>
  <p id="lockMsg">请找这个文件的管理者 <b>729594565@qq.com</b> 获取最新版本文件。</p>
  <a class="mail" id="lockMail" href="mailto:729594565@qq.com?subject=%E8%AF%B7%E6%B1%82%E6%9C%80%E6%96%B0%E7%89%88%E6%9C%AC%E7%9A%84%E6%B8%B8%E6%88%8F%E5%BA%93%E6%96%87%E4%BB%B6">发送邮件索取</a>
  <p class="sub" id="lockSub"></p>
</div>

<


<script>
(function(){
let D=Array.isArray(window.__D)?window.__D:null;
const CAT=__CATJS__, ENG=__ENGJS__;
const STL={plain:'明文可读',packed:'打包可解',enc:'疑似加密'};
const PAGE=80;
let st='', shown=0, cur=[];
const $=id=>document.getElementById(id);
const fmtB=b=>b>=1e9?(b/1e9).toFixed(2)+' GB':b>=1e6?(b/1e6).toFixed(1)+' MB':(b/1e3).toFixed(0)+' KB';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function snack(m){const t=$('snack');t.textContent=m;t.classList.add('show');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('show'),1700);}
function copy(txt){
  if(!txt){ snack('该局没有整包 ZIP 地址'); return; }
  const done=()=>snack('已复制 ZIP 地址');
  function manual(){
    const b=$('copyBox'), u=$('copyUrl'); if(!b){ snack('当前环境不支持剪贴板，请长按按钮或手动复制'); return; }
    u.value=txt; b.classList.add('on'); setTimeout(()=>{ try{u.focus();u.select();u.setSelectionRange(0,txt.length);}catch(e){} },60);
  }
  function legacy(){
    try{
      const ta=document.createElement('textarea'); ta.value=txt; ta.setAttribute('readonly','');
      ta.style.cssText='position:fixed;left:-9999px;top:0;opacity:0';
      document.body.appendChild(ta); ta.focus(); ta.select(); ta.setSelectionRange(0,txt.length);
      const ok=document.execCommand('copy'); document.body.removeChild(ta); return ok;
    }catch(e){ return false; }
  }
  if(navigator.clipboard && window.isSecureContext && navigator.clipboard.writeText){
    navigator.clipboard.writeText(txt).then(done).catch(()=>{ if(legacy()) done(); else manual(); });
  }else if(legacy()){ done(); }
  else{ manual(); }
}
$('copyClose').addEventListener('click',()=>$('copyBox').classList.remove('on'));
$('copyBox').addEventListener('click',e=>{ if(e.target.id==='copyBox') $('copyBox').classList.remove('on'); });
$('copySel').addEventListener('click',()=>{ const u=$('copyUrl'); u.focus(); u.select(); u.setSelectionRange(0,u.value.length);
  try{ if(navigator.clipboard&&window.isSecureContext) navigator.clipboard.writeText(u.value).then(()=>snack('已复制 ZIP 地址')); else { document.execCommand('copy'); snack('已复制 ZIP 地址'); } }catch(e){} });

/* 主题 */
const root=document.documentElement;
const saved=localStorage.getItem('bg-theme');
root.dataset.theme = saved || 'dark';
$('theme').addEventListener('click',()=>{
  const next=root.dataset.theme==='dark'?'light':'dark';
  root.dataset.theme=next; localStorage.setItem('bg-theme',next);
  document.querySelector('meta[name="theme-color"]').setAttribute('content', next==='dark'?'#131218':'#FBF8FF');
});

/* ── 分享 · 期限 · 完整性自检 ── */
const OWNER='729594565@qq.com';
const SKEY='cysj2-mirror::2026-12::'+'share-v1';
function fnv(s){let a=0x811c9dc5,b=0x9e3779b9;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);
  a=((a^c)*0x01000193)>>>0;b=((b+c)*(i%11+5))>>>0;}return a.toString(16).padStart(8,'0')+b.toString(16).padStart(8,'0');}
let __fp=null;
function FP(){ if(__fp)return __fp; let a=0x811c9dc5,b=0x9e3779b9,n=0;
  for(let i=0;i<D.length;i++){const r=D[i],t=r[0]+'|'+r[1]+'|'+(r[14]|0);n+=t.length;
    for(let j=0;j<t.length;j++){const c=t.charCodeAt(j);a=((a^c)*0x01000193)>>>0;b=((b+c)*(j+7))>>>0;}}
  __fp=a.toString(16).padStart(8,'0')+b.toString(16).padStart(8,'0')+'-'+n.toString(16)+'-'+D.length;return __fp;}
function SG(exp){let s=SKEY+'#'+exp+'#'+FP();for(let i=0;i<8;i++)s=fnv(s+'|'+i);return s;}

(function(){                                   /* 打开即校验：加密标记 / 期限 / 内容指纹 */
  const g=n=>{const e=document.querySelector('meta[name="'+n+'"]');return e?(e.getAttribute('content')||''):'';};
  const exp=g('lib-exp'), sig=g('lib-sig'), enc=g('lib-lock'), lk=$('lock');
  const expN=parseInt(exp,10)||0, expired=expN&&Date.now()>expN;
  function lockExpired(){
    const d=new Date(expN), p=n=>String(n).padStart(2,'0');
    lk.classList.add('on'); document.body.style.overflow='hidden';
    $('lockTitle').textContent='这个文件已过期';
    $('lockSub').textContent='已于 '+d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+' 到期';
  }
  if(enc==='1'){ if(expired) lockExpired(); return; }   /* 加密副本：完整性由 AES-GCM 保证 */
  if(!exp && !sig) return;                               /* 母版原件 */
  if(sig!==SG(exp)){
    lk.classList.add('on'); document.body.style.overflow='hidden';
    $('lockTitle').textContent='文件校验未通过';
    $('lockMsg').innerHTML='这份文件的内容与管理者发出的原件不一致，可能已被修改，或不是原始副本。<br>请找这个文件的管理者 <b>'+OWNER+'</b> 获取最新版本文件。';
    $('lockSub').textContent='校验值不匹配'; return;
  }
  if(expired) lockExpired();
})();

/* ── 口令解密 ── */
function b64d(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u;}
function b64e(u){let s='';const CH=0x8000;for(let i=0;i<u.length;i+=CH)s+=String.fromCharCode.apply(null,u.subarray(i,i+CH));return btoa(s);}
async function deriveKey(pass,salt){
  const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(pass),'PBKDF2',false,['deriveKey']);
  return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:150000,hash:'SHA-256'},
    base,{name:'AES-GCM',length:256},false,['encrypt','decrypt']);
}
function showUnlock(){
  const u=$('unlock'); u.classList.add('on'); document.body.style.overflow='hidden';
  const inp=$('passIn'), btn=$('unlockGo'), err=$('unlockErr');
  if(!crypto.subtle){ err.textContent='当前浏览器不支持解密，请用 Chrome / Edge 打开'; return; }
  async function go(){
    const v=inp.value.trim().replace(/：/g,':'); if(!v)return;   /* 全角冒号自动转英文 */
    btn.disabled=true; btn.textContent='解锁中…'; err.textContent='';
    try{
      const m=window.__D;
      const key=await deriveKey(v,b64d(m.salt));
      let pt=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:b64d(m.iv)},key,b64d(m.ct)));
      if(m.z){
        let unz=null;
        try{ if(typeof DecompressionStream!=='undefined'){ unz=new Uint8Array(await new Response(new Blob([pt]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); } }catch(_){}
        if(!unz){ if(window.fflate&&fflate.gunzipSync){ unz=fflate.gunzipSync(pt); } else { throw new Error('no gunzip'); } }
        pt=unz;
      }
      const arr=JSON.parse(new TextDecoder().decode(pt));
      D=arr; window.__D=null;
      u.classList.remove('on'); u.style.display='none'; document.body.style.overflow='';
      boot();
    }catch(e){ err.textContent='口令不正确，或文件已损坏'; btn.disabled=false; btn.textContent='解锁'; inp.select(); }
  }
  btn.addEventListener('click',go);
  inp.addEventListener('keydown',e=>{ if(e.key==='Enter'){e.preventDefault();go();} });
  setTimeout(()=>inp.focus(),150);
}


const IS_ENC = (document.querySelector('meta[name="lib-lock"]')||{}).content==='1';
function paintWM(txt){
  if(!txt) return;
  const w=document.createElement('div'); w.className='wm';
  const stamp=txt+' · '+OWNER;
  for(let i=0;i<48;i++){const s=document.createElement('i'); s.textContent=stamp; w.appendChild(s);}
  document.body.appendChild(w);
  const b=document.createElement('div'); b.className='wmb';
  b.textContent='© '+txt+'\n'+OWNER;
  b.style.whiteSpace='pre-line';
  document.body.appendChild(b);
}
function fmtDur(ms){
  if(!ms) return '长期';
  const mi=Math.round(ms/60000);
  if(mi<60) return mi+'分钟';
  const h=ms/3600000;
  if(h<24) return (Math.round(h*10)/10)+'小时';
  return Math.round(ms/86400000)+'天';
}
function customMs(){
  const n=parseFloat($('customNum').value)||0, u=+$('customUnit').value;
  return Math.max(0,Math.round(n*u*1000));
}
async function buildShare(ms,pass){
  if(IS_ENC) throw new Error('这份是只读副本，无法再次分享');
  const exp=ms?String(Date.now()+ms):'0';
  const c=document.documentElement.cloneNode(true), q=s=>c.querySelector(s);
  const L=q('#list'); if(L)L.innerHTML='';
  const M=q('#more'); if(M)M.hidden=true;
  const C=q('#count'); if(C)C.textContent='';
  const N=q('#pName'); if(N)N.textContent='';
  const F=q('#pFrame'); if(F)F.removeAttribute('src');
  const P=q('#player'); if(P)P.classList.remove('on');
  q('#shareVeil').classList.remove('on');
  q('#lock').classList.remove('on');
  q('#unlock').classList.remove('on');
  const W=q('.wm'); if(W)W.remove();
  c.classList.remove('plain');   /* 加密副本一律不允许继承明文标记 */
  const U=q('#unlock');   /* 克隆自运行态，需按副本类型重设 */
  if(U){
    if(pass){ U.classList.add('on'); U.style.display='flex'; }
    else { U.classList.remove('on'); U.style.display='none'; }
  }
  c.querySelector('meta[name="lib-exp"]').setAttribute('content',exp);
  const markEl=c.querySelector('meta[name="lib-mark"]');
  if(markEl) markEl.setAttribute('content',($('shareMark')&&$('shareMark').value||'').trim());
  const sigEl=c.querySelector('meta[name="lib-sig"]'), encEl=c.querySelector('meta[name="lib-lock"]');
  const dEl=q('#libdata');
  if(pass){
    const salt=crypto.getRandomValues(new Uint8Array(16)), iv=crypto.getRandomValues(new Uint8Array(12));
    const key=await deriveKey(pass,salt);
    const ct=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv},key,
      new TextEncoder().encode(JSON.stringify(D))));
    dEl.textContent='window.__D={"v":1,"n":'+D.length+',"salt":"'+b64e(salt)+'","iv":"'+b64e(iv)+'","ct":"'+b64e(ct)+'"};';
    sigEl.setAttribute('content',''); encEl.setAttribute('content','1');
  }else{
    sigEl.setAttribute('content',SG(exp)); encEl.setAttribute('content','');
  }
  return '<!doctype html>\n'+c.outerHTML;
}
async function saveShare(){
  const sel=document.querySelector('#shareOpts .opt[aria-checked="true"]');
  let ms = sel ? +sel.dataset.ms : customMs();
  if(!sel && !ms){ snack('请填写自定义时长'); return; }
  if(ms && ms<60000){ snack('最短 1 分钟'); return; }
  const pass=($('sharePass').value||'').trim();
  const mark=($('shareMark').value||'').trim();
  if(!mark){ snack('请填写接收者水印，用于溯源'); $('shareMark').focus(); return; }
  if(pass && pass.length<4){ snack('口令至少 4 位'); return; }
  const btn=$('shareGo'), oldTxt=btn.textContent;
  btn.disabled=true; btn.textContent=pass?'加密生成中…':'生成中…';
  try{
    const html=await buildShare(ms,pass);
    const d=new Date(), p=n=>String(n).padStart(2,'0');
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));
    a.download='创游世界游戏库-'+d.getFullYear()+p(d.getMonth()+1)+p(d.getDate())+'-'+(pass?'加密':'公开')+'-'+fmtDur(ms)+'有效.html';
    document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),8000);
    $('shareVeil').classList.remove('on');
    snack((pass?'已生成加密文件，':'已生成文件，')+fmtDur(ms)+'后到期');
  }catch(err){ snack('生成失败：'+(err.message||'浏览器不支持')); }
  btn.disabled=false; btn.textContent=oldTxt;
}
$('shareBtn').addEventListener('click',()=>{ if($('lock').classList.contains('on'))return; $('shareVeil').classList.add('on'); });
$('shareCancel').addEventListener('click',()=>$('shareVeil').classList.remove('on'));
$('shareGo').addEventListener('click',saveShare);
$('shareVeil').addEventListener('click',e=>{ if(e.target===$('shareVeil'))$('shareVeil').classList.remove('on'); });
$('shareOpts').addEventListener('click',e=>{ const o=e.target.closest('.opt'); if(!o)return;
  [...$('shareOpts').children].forEach(x=>x.setAttribute('aria-checked',String(x===o))); });
['customNum','customUnit'].forEach(id=>{
  const el=$(id); if(!el)return;
  ['input','change'].forEach(ev=>el.addEventListener(ev,()=>{
    [...$('shareOpts').children].forEach(x=>x.setAttribute('aria-checked','false'));
  }));
});

function boot(){
const LIVE=D.length;
if(IS_ENC){
  const sb=$('shareBtn'); if(sb){ sb.style.display='none'; sb.setAttribute('aria-hidden','true'); }
  paintWM((document.querySelector('meta[name="lib-mark"]')||{}).content||'');
}
function apply(){
  const q=$('q').value.trim().toLowerCase(), cat=$('cat').value, eng=$('eng').value, s=$('sort').value;
  cur=D.filter(r=>{
    if(st==='retired'){ if(!r[18])return false; }
    else if(st){ if(r[18])return false; if(r[17]!==st)return false; }
    if(cat&&r[3]!==cat)return false;
    if(eng&&r[4]!==eng)return false;
    if(!q)return true;
    return (r[1]+' '+r[2]+' '+r[0]+' '+r[6]+' '+r[7]).toLowerCase().includes(q);
  });
  if(s==='size')cur.sort((a,b)=>b[14]-a[14]);
  else if(s==='files')cur.sort((a,b)=>b[13]-a[13]);
  else if(s==='title')cur.sort((a,b)=>a[1].localeCompare(b[1],'zh-Hans-CN'));
  else cur.sort((a,b)=>b[15]-a[15]||a[1].localeCompare(b[1],'zh-Hans-CN'));
  shown=0;$('list').innerHTML='';
  $('count').textContent=cur.length.toLocaleString()+' / '+LIVE.toLocaleString()+' 局';
  render();
}

function render(){
  const end=Math.min(shown+PAGE,cur.length), buf=[];
  for(let i=shown;i<end;i++){
    const r=cur[i], stt=r[17]||'plain';
    const cover=r[8]?`<img loading="lazy" src="${esc(r[8])}" alt="">`:esc((r[1]||'?').slice(0,1));
    buf.push(`<div class="row">
  <div class="thumb">${cover}</div>
  <div class="main">
    <div class="title"><a href="${esc(r[10]||r[11]||'#')}" target="_blank" rel="noreferrer">${esc(r[1])}</a></div>
    <div class="meta">
      <span class="pill ${stt}"><i class="dot"></i>${STL[stt]}</span>
      ${r[18]?'<span class="pill retired">已下架</span>':''}
      <span>${esc(r[2]||'未知作者')}</span>
      <span class="pill cat">${esc(CAT[r[3]]||r[3]||'未分类')}</span>
      <span class="pill eng">${esc(ENG[r[4]]||r[4]||'—')}</span>
      <span class="pill">${r[5]==='portrait'?'竖屏':'横屏'}</span>
      <span>${r[13]} 个文件 · ${fmtB(r[14])}</span>
      <span class="id">${esc(r[0])}</span>
    </div>
    <div class="desc">${esc(r[6]||r[7]||'')}</div>
  </div>
  <div class="acts">
    <div class="btns">
      <a class="btn filled" href="${esc(r[10]||'#')}" data-play="${esc(r[10]||'')}" data-name="${esc(r[1])}">试玩</a>
      <a class="btn tonal" href="${esc(r[11]||'#')}" target="_blank" rel="noreferrer">构建</a>
    </div>
    <button class="btn text" data-zip="${esc(r[12])}">复制整包 ZIP</button>
  </div>
</div>`);
  }
  if(!cur.length && !shown){$('list').innerHTML='<div class="empty">没有匹配的游戏，换个关键词或筛选条件试试</div>';}
  else $('list').insertAdjacentHTML('beforeend',buf.join(''));
  shown=end;
  const rest=cur.length-shown;
  $('more').hidden=rest<=0;
  if(rest>0)$('more').querySelector('span').textContent='加载更多 · 还剩 '+rest.toLocaleString()+' 局';
}

const pl=$('player'), fr=$('pFrame');
function openPlayer(url,name){
  if(!url){snack('该局没有试玩地址');return;}
  $('pName').textContent=name||''; $('pOpen').href=url;
  fr.src=url; pl.classList.add('on');
  try{ history.pushState({player:1},''); }catch(e){}
  try{ localStorage.setItem('bg-last', JSON.stringify({u:url,n:name})); }catch(e){}
}
function closePlayer(fromPop){ pl.classList.remove('on'); fr.src='about:blank';
  if(!fromPop){ try{ if(history.state&&history.state.player) history.back(); }catch(e){} } }
$('closePlayer').addEventListener('click',closePlayer);
document.addEventListener('keydown',e=>{ if(e.key==='Escape'&&pl.classList.contains('on')) closePlayer(); });
window.addEventListener('popstate',()=>{ if(pl.classList.contains('on')){ closePlayer(true); } });
$('list').addEventListener('click',e=>{
  const a=e.target.closest('[data-play]');
  if(a){ e.preventDefault(); openPlayer(a.getAttribute('data-play'), a.getAttribute('data-name')); }
  const b=e.target.closest('[data-zip]');
  if(b)copy(b.getAttribute('data-zip'));
});
$('chips').addEventListener('click',e=>{
  const c=e.target.closest('.chip'); if(!c)return;
  st=c.dataset.st;
  [...$('chips').querySelectorAll('.chip')].forEach(x=>x.setAttribute('aria-pressed', String(x===c)));
  apply();
});
$('q').addEventListener('input',()=>{clearTimeout(window._t);window._t=setTimeout(apply,180);});
['cat','eng','sort'].forEach(id=>$(id).addEventListener('change',apply));
$('more').addEventListener('click',render);



const tb=$('toolbar');
new IntersectionObserver(([e])=>{tb.classList.toggle('stuck',!e.isIntersecting);},{rootMargin:'-12px 0px 0px 0px'}).observe(tb);
apply();
}
if(D) boot(); else showUnlock();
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
    btn.style.cssText='position:fixed;right:14px;bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:70;height:44px;padding:0 18px;border:0;border-radius:999px;background:#7d90f0;color:#0b0d12;font-weight:700;font-size:14px;box-shadow:0 8px 22px rgba(0,0,0,.35);cursor:pointer';
    btn.onclick=function(){ if(!dp) return; dp.prompt(); dp.userChoice.then(function(r){ if(r&&r.outcome==='accepted'&&btn){ btn.remove(); btn=null; } }); dp=null; };
    document.body.appendChild(btn);
  }
  window.addEventListener('beforeinstallprompt',function(e){ e.preventDefault(); dp=e; mk(); });
  window.addEventListener('appinstalled',function(){ if(btn){ btn.remove(); btn=null; } });
})();
</script>
<script>
/* 访问记录上报：仅加密副本启用，URL 由生成脚本注入 meta[name="lib-collect"] */
(function(){
  var u=(document.querySelector('meta[name="lib-collect"]')||{}).content||'';
  if(!u) return;
  function devId(){
    try{ var k='bg-did', v=localStorage.getItem(k); if(!v){ v=Math.random().toString(36).slice(2,10)+Date.now().toString(36); localStorage.setItem(k,v);} return v; }catch(e){ return ''; }
  }
  function send(){
    var m=(document.querySelector('meta[name="lib-mark"]')||{}).content||'';
    var payload={
      mark:m, url:location.href.split('#')[0], ref:document.referrer||'',
      ua:navigator.userAgent||'', platform:navigator.platform||'',
      lang:navigator.language||'', langs:(navigator.languages||[]).join(','),
      tz:(window.Intl&&Intl.DateTimeFormat)?Intl.DateTimeFormat().resolvedOptions().timeZone:'',
      sw:screen.width, sh:screen.height, dpr:window.devicePixelRatio||1,
      touch:('ontouchstart' in window)?1:0, cores:navigator.hardwareConcurrency||0,
      mem:navigator.deviceMemory||0, did:devId(), ts:new Date().toISOString()
    };
    var body=JSON.stringify(payload);
    try{
      if(navigator.sendBeacon && navigator.sendBeacon(u, new Blob([body],{type:'text/plain'}))) return;
    }catch(e){}
    try{ fetch(u,{method:'POST',mode:'cors',keepalive:true,headers:{'Content-Type':'text/plain'},body:body}).catch(function(){}); }catch(e){}
  }
  try{ send(); }catch(e){}
})();
</script>
</body></html>"""

html = (TPL
        .replace('__TOTAL__', f'{len(recs):,}')
        .replace('__PLAIN__', f"{cnt['plain']:,}")
        .replace('__DATE__', DATE_TAG)
        .replace('__RETIRED__', f'{RETIRED_N:,}')
        .replace('__PACKED__', f"{cnt['packed']:,}")
        .replace('__ENC__', f"{cnt['enc']:,}")
        .replace('__CATOPTS__', cat_opts)
        .replace('__ENGOPTS__', eng_opts)
        .replace('__DATA__', data)
        .replace('__FFLATE__', open(_os.path.join('vendor','fflate.umd.js'), encoding='utf-8').read())
        .replace('__CATJS__', CATJS)
        .replace('__ENGJS__', ENGJS))

# 母版自检：分享·期限·校验三件套缺一即中止，避免母版功能被改丢
MUST = ['id="shareBtn"', 'name="lib-exp"', 'name="lib-sig"', 'id="lock"',
        '729594565@qq.com', 'function buildShare', 'function SG',
        # 母版必须保持：数据明文数组 + 未加密标记（加密只发生在分享副本里）
        '<script id="libdata">window.__D=[',
        '<meta name="lib-lock" content="">', 'id="shareMark"', 'class="lock on" id="unlock"', 'id="copyBox"', 'function legacy()']
missing = [m for m in MUST if m not in html]
if missing:
    raise SystemExit('母版功能缺失，已中止写入：%s' % missing)

open('out/全部游戏-M3.html', 'w', encoding='utf-8').write(html)
print('written MB', round(len(html)/1048576, 2), 'games', len(recs), dict(cnt))
