# -*- coding: utf-8 -*-
"""由明文母版生成「单文件口令版」：整份 HTML 自带口令框，可离线发给个人。
用法：python3 gen_single.py [口令] [水印]
"""
import os, sys, json, base64, zlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

PASS = sys.argv[1] if len(sys.argv) > 1 else 'cysj6256'
MARK=''
SRC = 'out/全部游戏-M3.html'
b64 = lambda b: base64.b64encode(b).decode()

src = open(SRC, encoding='utf-8').read()
head = '<script id="libdata">window.__D='
i = src.index(head) + len(head)
j = src.index(';</script>', i)
arr = src[i:j]
n = len(json.loads(arr))
import datetime as _dt
MARK = sys.argv[2] if len(sys.argv) > 2 else ('假期未知工作室所有 · %d局版 · %s' % (n, _dt.datetime.now().strftime('%Y-%m-%d %H:%M')))

salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=150000).derive(PASS.encode())
co = zlib.compressobj(9, zlib.DEFLATED, 31)
raw = co.compress(arr.encode()) + co.flush()
ct = AESGCM(key).encrypt(iv, raw, None)
blob = json.dumps({'v': 1, 'n': n, 'z': 1, 'salt': b64(salt), 'iv': b64(iv), 'ct': b64(ct)}, separators=(',', ':'))

out = src[:i] + blob + src[j:]
out = out.replace('<meta name="lib-lock" content="">', '<meta name="lib-lock" content="1">', 1)
out = out.replace('<meta name="lib-mark" content="">', '<meta name="lib-mark" content="%s">' % MARK, 1)

def _collect_url():
    import json as _j, os as _o
    try:
        u = (_j.load(open('data/collect.json', encoding='utf-8')).get('url') or '').strip()
    except Exception:
        u = ''
    return u or _o.environ.get('COLLECT_URL', '').strip()
_CU = _collect_url()
if _CU:
    out = out.replace('<meta name="lib-collect" content="">', '<meta name="lib-collect" content="%s">' % _CU, 1)
assert 'name="lib-lock" content="1"' in out and '"ct":"' in out
assert '<script id="libdata">window.__D=[["GD:' not in out      # 确认无明文
assert 'showUnlock' in out and 'if(D) boot(); else showUnlock();' in out

name = 'out/全部游戏-%d-加密.html' % n
open(name, 'w', encoding='utf-8').write(out)
import shutil
shutil.copy('out/入口.html', 'out/index.html')
print('%s  %.2f MB  %d 条  口令 %s' % (name, len(out) / 1048576, n, PASS))