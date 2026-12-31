// Run on a market-lab page (http://localhost:8810). Returns one finished day's 5-minute bars, packed, for paper/ingest.py.
// Set DAY first, for example: const DAY = '2027-01-01';
const j = await fetch('/api/sm/replay?date=' + DAY + '&m=375').then(r => r.json());
if (j.error) throw new Error(j.error);
const rows = [['NIFTY', j.indices.NIFTY]].concat(j.stocks.map(s => [s.sym, s])), head = [], buf = [];
const put = x => { let z = x >= 0 ? x * 2 : -x * 2 - 1; while (z > 127) { buf.push(z & 127 | 128); z = Math.floor(z / 128); } buf.push(z); };
for (const [sym, s] of rows) {
  if (!s || !s.path || s.path.length - 1 !== s.bars.length) continue;
  head.push([sym, s.bars.length]); let pc = 0, ps = -1;
  s.bars.forEach((b, i) => { const k = Math.round(s.path[i + 1][0] / 5) - 1, [o, h, l, c] = b.map(v => Math.round(v * 100));
    [k - ps, o - pc, h - Math.max(o, c), Math.min(o, c) - l, c - o].forEach(put); ps = k; pc = c; });
}
const H = new TextEncoder().encode(JSON.stringify({ day: DAY, head })), u = new Uint8Array(4 + H.length + buf.length);
new DataView(u.buffer).setUint32(0, H.length); u.set(H, 4); u.set(buf, 4 + H.length);
const z = new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer());
let b = ''; for (let i = 0; i < z.length; i += 32768) b += String.fromCharCode(...z.subarray(i, i + 32768));
'DAYBARS:' + btoa(b) + ':END' + ' '.repeat(60000) + '.'
