#!/usr/bin/env python3
"""创游世界镜像每日更新：抓目录 -> 补构建清单 -> 出 HTML/APP 数据。

只做增量：已抓过的构建不再重复请求。
输出：data/all_games.json、data/build_files.json、data/diff_latest.json
"""
import json
import struct
import time
import urllib.request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
API = 'https://builda-godot-api.poni.fun/game/list'
PLAY = 'https://builda-godot-play.poni.fun/cysj2/release/'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; builda-mirror/1.0)'}


def http(url, data=None, rng=None, timeout=40):
    req = urllib.request.Request(url, data=data, headers=dict(UA))
    if rng:
        req.add_header('Range', rng)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()


def fetch_catalog():
    """GET /game/list?page=&perPage=（POST 方式的分页参数自 12-08 起失效，改走 GET）。"""
    items, page, total, prev = [], 1, None, set()
    while True:
        qs = urlencode({'sort': 'new', 'category': '', 'q': '',
                        'page': page, 'perPage': 500})
        b = json.loads(http(f'{API}?{qs}')[2]).get('body', {})
        total = total or b.get('total')
        chunk = b.get('items', [])
        if not chunk:
            break
        cur = {c.get('id') for c in chunk}
        # 分页降级检测：服务端若忽略翻页参数、重复吐同一页，直接判失败
        if page > 1 and prev and len(cur & prev) >= len(cur) * 0.9:
            raise RuntimeError(f'分页重复：第 {page} 页与上一页重合 {len(cur & prev)}/{len(cur)}')
        prev = cur
        items += chunk
        page += 1
        if total and len(items) >= total:
            break
    return items


def zip_listing(hash_):
    """读 ZIP 尾部中央目录，拿文件清单。"""
    url = f'{PLAY}bundles/{hash_}.zip'
    _, hd, _ = http(url, rng='bytes=0-0')
    cr = hd.get('content-range', '')
    total = int(cr.split('/')[-1]) if '/' in cr else int(hd.get('content-length', 0))
    if not total:
        raise RuntimeError('no size')
    tail = min(total, 262144)
    _, _, data = http(url, rng=f'bytes={total - tail}-{total - 1}')
    i = data.rfind(b'PK\x05\x06')
    if i < 0:
        raise RuntimeError('no eocd')
    cd_size, cd_off = struct.unpack('<II', data[i + 12:i + 20])
    if cd_off == 0xFFFFFFFF:
        raise RuntimeError('zip64')
    base = total - len(data)
    blob = data[cd_off - base: cd_off - base + cd_size] if cd_off >= base \
        else http(url, rng=f'bytes={cd_off}-{cd_off + cd_size - 1}')[2]
    p, files = 0, []
    while p + 46 <= len(blob) and blob[p:p + 4] == b'PK\x01\x02':
        nl, el, cl = struct.unpack('<HHH', blob[p + 28:p + 34])
        us = struct.unpack('<I', blob[p + 24:p + 28])[0]
        files.append({'path': blob[p + 46:p + 46 + nl].decode('utf-8', 'replace'),
                      'bytes': us})
        p += 46 + nl + el + cl
    return files


PLAYABLE = Path(__file__).resolve().parent / 'data' / 'playable.json'


def probe_playable(games):
    """探测构建入口页 index.html 是否真的能打开（200/206）。只测没测过的。"""
    known = json.load(open(PLAYABLE)) if PLAYABLE.exists() else {}
    todo = [g for g in games if g['id'] not in known]
    if False:  # 需要重测已判失效的条目时，改这里
        todo = [g for g in games if not known.get(g['id'], True)]
    if not todo:
        return known, 0, 0

    def one(g):
        bp = (g.get('buildPrefix') or '').strip('/')
        if not bp.startswith('builds/'):
            return g['id'], False
        try:
            http(f'{PLAY.rstrip("/")}/{bp}/index.html', rng='bytes=0-0', timeout=12)
            return g['id'], True
        except Exception:
            return g['id'], False

    ok = 0
    with ThreadPoolExecutor(max_workers=24) as ex:
        for gid, good in ex.map(one, todo):
            known[gid] = good
            ok += 1 if good else 0
    json.dump(known, open(PLAYABLE, 'w'))
    return known, len(todo), ok



RETIRED = DATA / 'retired.json'


def _alive(g):
    bp = (g.get('buildPrefix') or '').strip('/')
    if not bp.startswith('builds/'):
        return False
    try:
        return http(f'{PLAY.rstrip("/")}/{bp}/index.html', rng='bytes=0-0', timeout=12)[0] in (200, 206)
    except Exception:
        return False


def update_retired(old, live):
    """把「从榜单消失」的作品归档，并每周复检一次入口是否还活着。"""
    doc = json.load(open(RETIRED)) if RETIRED.exists() else {}
    items = {x['id']: x for x in doc.get('items', [])}
    today = time.strftime('%Y-%m-%d')

    gone = [g for i, g in old.items() if i not in live]
    new = [g for g in gone if g['id'] not in items]
    if new:
        with ThreadPoolExecutor(max_workers=24) as ex:
            flags = list(ex.map(_alive, new))
        for g, ok in zip(new, flags):
            y = dict(g)
            y['_alive'] = ok
            y['_retiredAt'] = today
            items[g['id']] = y
        print(f'retired +{len(new)}（可玩 {sum(flags)}）', flush=True)

    last = doc.get('lastProbe') or ''
    def _days(a, b):
        import datetime as _d
        ya, ma, da = map(int, a.split('-'))
        yb, mb, db = map(int, b.split('-'))
        return (_d.date(ya, ma, da) - _d.date(yb, mb, db)).days

    if not last or _days(today, last) >= 7:
        pool = [x for x in items.values() if x.get('_alive')]
        if pool:
            with ThreadPoolExecutor(max_workers=24) as ex:
                flags = list(ex.map(_alive, pool))
            for x, ok in zip(pool, flags):
                x['_alive'] = ok
            print(f'retired 周检 {len(pool)} 条，仍可玩 {sum(flags)}', flush=True)
        last = today

    json.dump({'updated': time.strftime('%Y-%m-%d %H:%M'), 'lastProbe': last,
               'items': list(items.values())}, open(RETIRED, 'w'), ensure_ascii=False)
    return len(items), sum(1 for x in items.values() if x.get('_alive'))


DETAIL_API = 'https://builda-godot-api.poni.fun/game/detail'


def enrich_from_detail(games):
    """目录接口自 12-16 起不再返回 buildPrefix/playUrl/bundleUrl。
    这里每天抽 2 条探测 /game/detail 是否恢复返回；若恢复，批量补全缺字段的条目。"""
    import json as _json
    miss = [g for g in games if not (g.get('buildPrefix') or '').strip()]
    if not miss:
        return 0
    def detail(gid):
        try:
            st, _, b = http(DETAIL_API, data=_json.dumps({'id': gid}).encode(),
                            timeout=20)
            return _json.loads(b).get('body', {}).get('game', {})
        except Exception:
            return {}
    probe = [detail(g['id']) for g in miss[:2]]
    if not any((p.get('buildPrefix') or '').strip() for p in probe):
        print('detail 接口仍不返回构建字段（缺 %d 条）' % len(miss), flush=True)
        return 0
    def one(g):
        d = detail(g['id'])
        if (d.get('buildPrefix') or '').strip():
            for k in BUILD_KEYS:
                if not g.get(k) and d.get(k):
                    g[k] = d[k]
            return 1
        return 0
    fixed = 0
    with ThreadPoolExecutor(max_workers=16) as ex:
        for n in ex.map(one, miss):
            fixed += n
    print('detail 已恢复返回构建字段，补全 %d / %d' % (fixed, len(miss)), flush=True)
    return fixed


def main():
    t0 = time.time()
    old_path = DATA / 'all_games.json'
    old = {g['id']: g for g in json.load(open(old_path))} if old_path.exists() else {}

    try:
        items = fetch_catalog()
    except Exception as e:
        print(f'ABORT 目录抓取失败：{e}，已保留旧数据', flush=True)
        return
    live = {g['id']: g for g in items}
    # 目录接口自 12-16 起不再返回构建字段（buildPrefix/playUrl/bundleUrl…），
    # 用本地旧快照把同一 id 的构建字段补回去，避免每次更新把链接洗空。
    BUILD_KEYS = ('buildPrefix', 'buildEntry', 'playUrl', 'bundleUrl', 'bundleMd5',
                  'bundleVersion', 'bundleEntry', 'bundleSize', 'assetsVersion',
                  'assetsBaseUrl', 'assetsManifestUrl', 'releaseManifestUrl', 'sdkVersion')
    filled = 0
    for gid, g in live.items():
        o = old.get(gid)
        if not o or (g.get('buildPrefix') or '').strip():
            continue
        for k in BUILD_KEYS:
            if not g.get(k) and o.get(k):
                g[k] = o[k]
        if (g.get('buildPrefix') or '').strip():
            filled += 1
    print(f'catalog {len(live)} (was {len(old)}) 构建字段回填 {filled}', flush=True)
    try:
        enrich_from_detail(list(live.values()))
    except Exception as e:
        print('detail 补全失败（忽略）：', e, flush=True)
    # 安全阀：目录被接口异常截断（例如重复分页）时，绝不覆盖已有数据
    if len(old) > 100 and len(live) < len(old) * 0.9:
        json.dump(items, open(DATA / f'all_games.rejected_{time.strftime("%m%d_%H%M")}.json', 'w'),
                  ensure_ascii=False)
        print(f'ABORT 目录异常（{len(live)} vs {len(old)}），已保留旧数据', flush=True)
        return

    bf_path = DATA / 'build_files.json'
    bf = json.load(open(bf_path)) if bf_path.exists() else {}

    builds = {}
    for g in items:
        bp = (g.get('buildPrefix') or '').strip('/')
        if bp.startswith('builds/'):
            builds[bp.split('/', 1)[1]] = 1
    todo = [h for h in builds if h not in bf]
    print(f'builds {len(builds)} new {len(todo)}', flush=True)

    ok, errs = 0, []
    if todo:
        with ThreadPoolExecutor(max_workers=24) as ex:
            futs = {ex.submit(zip_listing, h): h for h in todo}
            for f in as_completed(futs):
                h = futs[f]
                try:
                    bf[h] = f.result()
                    ok += 1
                except Exception as e:
                    errs.append((h, str(e)))

    known, probed, playable_ok = probe_playable(items)

    added = [i for i in live if i not in old]
    removed = [i for i in old if i not in live]
    renamed = [{'id': k, 'from': old[k]['title'], 'to': live[k]['title']}
               for k in live if k in old and live[k].get('title') != old[k].get('title')]
    rebuilt = [k for k in live if k in old
               and live[k].get('bundleVersion') != old[k].get('bundleVersion')]

    diff = {'date': time.strftime('%Y-%m-%d %H:%M'), 'total': len(live),
            'added': len(added), 'removed': len(removed),
            'renamed': len(renamed), 'rebuilt': len(rebuilt),
            'addedSample': [{'id': i, 'title': live[i]['title']} for i in added[:8]],
            'renamedSample': renamed[:8],
            'crawl': {'new': len(todo), 'ok': ok, 'err': len(errs)},
            'probe': {'new': probed, 'playable': playable_ok,
                      'totalPlayable': sum(1 for v in known.values() if v)},
            'elapsed': round(time.time() - t0, 1)}

    ret_total, ret_alive = update_retired(old, live)
    diff['retired'] = {'total': ret_total, 'alive': ret_alive}

    json.dump(items, open(old_path, 'w'), ensure_ascii=False)
    json.dump(bf, open(bf_path, 'w'), ensure_ascii=False)
    json.dump(diff, open(DATA / 'diff_latest.json', 'w'), ensure_ascii=False, indent=1)

    print(json.dumps({k: diff[k] for k in ('total', 'added', 'removed', 'renamed',
                                           'rebuilt', 'elapsed')}, ensure_ascii=False))
    if errs:
        print('errors', errs[:5])


if __name__ == '__main__':
    main()
