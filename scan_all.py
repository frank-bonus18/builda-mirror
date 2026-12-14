#!/usr/bin/env python3
"""全量构建扫描：把库里每个构建的 ZIP 中央目录重读一遍，并逐个探入口。

用途：
  - 发现构建被删（ZIP 404）、内容变化（文件数/体积变了）、入口失效
  - 刷新 data/build_files.json 与 data/playable.json
输出：data/scan_report.json
"""
import json
import time
import collections
from concurrent.futures import ThreadPoolExecutor

from update_data import zip_listing, http, PLAY

DATA = 'data/'
games = json.load(open(DATA + 'all_games.json'))
old_files = json.load(open(DATA + 'build_files.json'))

# 哈希 -> 该构建挂在哪些游戏上
hash_games = collections.defaultdict(list)
for g in games:
    bp = (g.get('buildPrefix') or '').strip('/')
    if bp.startswith('builds/'):
        hash_games[bp.split('/', 1)[1]].append(g)

hashes = list(hash_games)
print(f'待扫描：{len(games)} 局 / {len(hashes)} 个构建', flush=True)
t0 = time.time()

# 1) ZIP 中央目录
def scan_zip(h):
    try:
        return h, zip_listing(h), None
    except Exception as e:
        return h, None, str(e)[:80]

files, zip_err = {}, []
done = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    for h, fl, err in ex.map(scan_zip, hashes):
        done += 1
        if fl is None:
            zip_err.append((h, err))
        else:
            files[h] = fl
        if done % 500 == 0:
            print(f'  ZIP {done}/{len(hashes)}  失败 {len(zip_err)}', flush=True)

# 2) 入口页
def probe(g):
    bp = (g.get('buildPrefix') or '').strip('/')
    try:
        return g['id'], http(f'{PLAY.rstrip("/")}/{bp}/index.html', rng='bytes=0-0', timeout=12)[0] in (200, 206)
    except Exception:
        return g['id'], False

alive, dead = {}, []
done = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    for gid, ok in ex.map(probe, games):
        alive[gid] = ok
        done += 1
        if not ok:
            dead.append(gid)
        if done % 1000 == 0:
            print(f'  入口 {done}/{len(games)}  失效 {len(dead)}', flush=True)

# 3) 与旧清单比对
changed = []
for h, fl in files.items():
    of = old_files.get(h)
    if of is None:
        continue
    a = (len(of), sum(f['bytes'] for f in of))
    b = (len(fl), sum(f['bytes'] for f in fl))
    if a != b:
        changed.append({'hash': h, 'games': [g['id'] for g in hash_games[h]],
                        'files': [a[0], b[0]], 'bytes': [a[1], b[1]]})
changed.sort(key=lambda x: -abs(x['bytes'][1] - x['bytes'][0]))

new_builds = [h for h in files if h not in old_files]

# 4) 落盘
merged = dict(old_files)
merged.update(files)
json.dump(merged, open(DATA + 'build_files.json', 'w'), ensure_ascii=False)
json.dump(alive, open(DATA + 'playable.json', 'w'))

report = {
    'time': time.strftime('%Y-%m-%d %H:%M'),
    'games': len(games), 'builds': len(hashes),
    'zipOk': len(files), 'zipFail': len(zip_err),
    'alive': sum(alive.values()), 'dead': len(dead),
    'changed': len(changed), 'newBuilds': len(new_builds),
    'zipFailSample': zip_err[:10],
    'deadSample': dead[:10],
    'changedSample': changed[:10],
    'elapsed': round(time.time() - t0, 1),
}
json.dump(report, open(DATA + 'scan_report.json', 'w'), ensure_ascii=False, indent=1)

print(json.dumps({k: report[k] for k in ('games', 'builds', 'zipOk', 'zipFail',
                                         'alive', 'dead', 'changed', 'newBuilds', 'elapsed')},
                 ensure_ascii=False), flush=True)
if zip_err:
    print('ZIP 失败样例', zip_err[:5], flush=True)
if changed:
    print('体积变化 Top5', [(c['games'][:1], c['bytes']) for c in changed[:5]], flush=True)
if dead:
    print('入口失效', dead[:10], flush=True)
