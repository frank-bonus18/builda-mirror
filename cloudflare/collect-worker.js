// 创游镜像 · 访问记录收集 Worker（Cloudflare Workers + KV）
// 路由：POST /collect 记录；GET /logs?key=ADMIN_KEY 查看；GET /export?key=ADMIN_KEY 导出 JSON
// 环境变量/绑定：LOGS（KV 命名空间）、ADMIN_KEY（查看密码，必填，自己设一串随机字符）、可选 FORWARD_URL（额外转发到 webhook）

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const cors = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });

    if (url.pathname === '/collect' && request.method === 'POST') {
      let p = {};
      try { p = JSON.parse(await request.text()); } catch (e) {}
      const cf = request.cf || {};
      const now = new Date();
      const cn = new Date(now.getTime() + 8 * 3600 * 1000).toISOString().replace('T', ' ').slice(0, 19);
      const rec = {
        time_cn: cn,
        ip: request.headers.get('CF-Connecting-IP') || '',
        country: cf.country || '',
        region: cf.region || '',
        city: cf.city || '',
        asn: cf.asn || '',
        isp: '', // Cloudflare 不直接给运营商名，可后续用 ipinfo 补
        mark: String(p.mark || '').slice(0, 200),
        ua: String(p.ua || '').slice(0, 400),
        platform: String(p.platform || '').slice(0, 80),
        lang: String(p.lang || '').slice(0, 40),
        langs: String(p.langs || '').slice(0, 120),
        tz: String(p.tz || '').slice(0, 60),
        sw: Number(p.sw) || 0,
        sh: Number(p.sh) || 0,
        dpr: Number(p.dpr) || 1,
        touch: Number(p.touch) || 0,
        cores: Number(p.cores) || 0,
        mem: Number(p.mem) || 0,
        did: String(p.did || '').slice(0, 40),
        ref: String(p.ref || '').slice(0, 300),
        url: String(p.url || '').slice(0, 300),
        ts: String(p.ts || now.toISOString()).slice(0, 40),
      };
      if (env.LOGS) {
        const key = 'r:' + String(Date.now()).padStart(14, '0') + ':' + Math.random().toString(36).slice(2, 8);
        await env.LOGS.put(key, JSON.stringify(rec), { expirationTtl: 90 * 24 * 3600 });
      }
      if (env.FORWARD_URL) {
        ctx.waitUntil(fetch(env.FORWARD_URL, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(rec),
        }).catch(() => {}));
      }
      return new Response('ok', { status: 204, headers: cors });
    }

    const key = url.searchParams.get('key') || '';
    if (url.pathname === '/logs' || url.pathname === '/export') {
      if (!env.ADMIN_KEY || key !== env.ADMIN_KEY) return new Response('403 forbidden', { status: 403 });
      if (!env.LOGS) return new Response('KV LOGS not bound', { status: 500 });
      const list = await env.LOGS.list({ prefix: 'r:', limit: 500 });
      const keys = list.keys.sort((a, b) => (a.name < b.name ? 1 : -1)); // 新→旧
      const items = [];
      for (const k of keys) {
        const v = await env.LOGS.get(k.name);
        if (v) { try { items.push(JSON.parse(v)); } catch (e) {} }
      }
      if (url.pathname === '/export') {
        return new Response(JSON.stringify(items, null, 2), {
          headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
        });
      }
      const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
      const rows = items.map((r) => `<tr><td>${esc(r.time_cn)}</td><td>${esc(r.ip)}</td><td>${esc(r.country)} ${esc(r.region)} ${esc(r.city)}</td><td>${esc(r.mark)}</td><td title="${esc(r.ua)}">${esc((r.platform || '') + ' ' + r.sw + 'x' + r.sh + ' x' + r.dpr + ' touch:' + r.touch)}</td><td>${esc(r.tz)} ${esc(r.lang)}</td><td>${esc(r.did)}</td><td>${esc(r.ref)}</td></tr>`).join('');
      const html = `<!doctype html><meta charset="utf-8"><title>访问记录</title><style>body{font:13px/1.5 system-ui;margin:16px;background:#f6f7fb;color:#222}table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #ddd;padding:5px 8px;vertical-align:top;word-break:break-all}th{background:#eee;position:sticky;top:0}h2{margin:6px 0 12px}</style><h2>访问记录（最近 ${items.length} 条，新→旧）</h2><p><a href="/export?key=${esc(key)}">导出 JSON</a></p><table><tr><th>时间(北京)</th><th>IP</th><th>地区</th><th>版本水印</th><th>设备/屏</th><th>时区/语言</th><th>设备ID</th><th>来源</th></tr>${rows}</table>`;
      return new Response(html, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });
    }

    return new Response('builda collect worker: POST /collect, GET /logs?key=...', { status: 200 });
  },
};