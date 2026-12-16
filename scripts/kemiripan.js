(() => {
  const R = window.RALLY, D = window.DRAFT;
  if (!R || !R.done || !D) return 'jalankan HARVEST dan isi window.DRAFT dulu';
  const STOP = new Set('a an the and or but if of to in on for with at by from as is are was were be been it its this that these those i you we they he she my your our their not no do does did have has had will would can could should just so than then there here what which who when where why how all any more most some such very also into about over out up only own same too like one'.split(' '));
  const BOIL = /\b(score|scores|criteria|criterion|meets|fully|demonstrates|exceptional|originality|authenticity|alignment|accurate|accuracy|compliance|engagement|technical|quality|tweet|tweets|post|author|content|campaign|similar|overall|strong|clear|clearly|effectively|while|however|minor|potential|hook|cta|structure|value|delivery|conversation)\b/gi;
  const tok = t => (String(t).toLowerCase().match(/\$?\d[\d,.]*%?[a-z]?|[a-z][a-z'-]+/g) || []).filter(w => !STOP.has(w) && w.length > 2);
  const CAT = ['Content Alignment', 'Information Accuracy', 'Campaign Compliance', 'Originality and Authenticity', 'Engagement Potential', 'Technical Quality'];
  const SH = ['CA', 'IA', 'CC', 'OA', 'EP', 'TQ'];
  const sc = s => CAT.map((c, j) => s.an[c] ? SH[j] + ' ' + s.an[c].s : '').filter(Boolean).join(' ');
  const docs = R.subs.map(s => tok(['Content Alignment', 'Originality and Authenticity', 'Engagement Potential'].map(c => s.an[c] ? s.an[c].a : '').join(' ').replace(BOIL, ' ')));
  const dq = tok(D), N = docs.length + 1, df = {};
  [dq, ...docs].forEach(d => new Set(d).forEach(w => df[w] = (df[w] || 0) + 1));
  const vec = d => { const c = {}; d.forEach(w => c[w] = (c[w] || 0) + 1); const v = {}; for (const w in c) v[w] = (1 + Math.log(c[w])) * Math.log((N + 1) / (df[w] + 0.5)); return v; };
  const cos = (a, b) => { let n = 0, x = 0, y = 0; for (const w in a) { n += a[w] * (b[w] || 0); x += a[w] * a[w]; } for (const w in b) y += b[w] * b[w]; return x && y ? n / Math.sqrt(x * y) : 0; };
  const vq = vec(dq);
  const rank = R.subs.map((s, i) => { const v = vec(docs[i]); return { s, c: cos(vq, v), shared: Object.keys(vq).filter(w => v[w]).sort((a, b) => vq[b] * v[b] - vq[a] * v[a]).slice(0, 8) }; }).sort((a, b) => b.c - a.c);
  R.similar = rank.slice(0, 15).map(r => r.s.tweet);
  const part1 = rank.slice(0, 15).map((r, i) => '#' + (i + 1) + ' sim ' + r.c.toFixed(2) + ' | @' + r.s.u + ' | ' + sc(r.s) + ' | x.com/i/status/' + r.s.tweet + '\n  kata sama: ' + r.shared.join(', ') + '\n  OA: ' + String(r.s.an['Originality and Authenticity'] ? r.s.an['Originality and Authenticity'].a : '').slice(0, 300)).join('\n\n');
  const seen = new Set(), quotes = [];
  R.subs.forEach(s => Object.values(s.an).forEach(x => { const re = /['"‘“]([^'"’”]{12,220})['"’”]/g; let m; while ((m = re.exec(x.a || ''))) { const k = s.u + '|' + m[1].toLowerCase(); if (!seen.has(k)) { seen.add(k); quotes.push({ q: m[1], u: s.u }); } } }));
  const sents = D.split(/(?<=[.!?])\s+|\n+/).filter(x => x.trim().length > 12);
  const part2 = sents.map(se => { const a = new Set(tok(se)); if (a.size < 2) return 'DRAF: ' + se.trim() + '\n   (tidak ada kutipan pesaing yang mirip: kalimat tanpa cukup kata Latin untuk dibandingkan)'; const best = []; quotes.forEach(q => { const b = new Set(tok(q.q)); if (b.size < 3) return; const inter = [...a].filter(w => b.has(w)).length; if (inter >= 2) best.push({ j: inter / a.size, q }); }); best.sort((x, y) => y.j - x.j); return 'DRAF: ' + se.trim() + '\n' + (best.length ? best.slice(0, 3).map(b => '   ~' + b.j.toFixed(2) + ' @' + b.q.u + ': "' + b.q.q + '"').join('\n') : '   (tidak ada kutipan pesaing yang mirip)'); }).filter(Boolean).join('\n\n');
  const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const out = '##### 1. SUBMISSION PALING MIRIP DENGAN DRAF (dari ' + R.subs.length + ', berdasarkan teks evaluasi CA+OA+EP)\n\n' + part1 + '\n\n##### 2. KALIMAT DRAF vs ' + quotes.length + ' KUTIPAN ASLI TWEET PESAING\n\n' + part2;
  document.body.innerHTML = '<article><pre style="white-space:pre-wrap">' + esc(out) + '</pre></article>';
  return 'kemiripan rendered';
})()
