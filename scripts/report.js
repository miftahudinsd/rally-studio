(() => {
  const R = window.RALLY;
  if (!R || !R.done) return 'RALLY belum siap, tunggu harvest selesai';
  const G = ['Content Alignment', 'Information Accuracy', 'Campaign Compliance', 'Originality and Authenticity'];
  const C = [...G, 'Engagement Potential', 'Technical Quality', 'Reply Quality'];
  const short = { 'Content Alignment': 'CA', 'Information Accuracy': 'IA', 'Campaign Compliance': 'CC', 'Originality and Authenticity': 'OA', 'Engagement Potential': 'EP', 'Technical Quality': 'TQ', 'Reply Quality': 'RQ' };
  const isText = s => s.an['Content Alignment'] && !/disabled|automatic pass/i.test(s.an['Content Alignment'].a);
  const T = R.subs.filter(isText);
  const head = (t, n) => String(t || '').slice(0, n);
  const tail = (t, n) => { t = String(t || ''); return t.length > n ? '...' + t.slice(-n) : t; };
  const line = s => '@' + s.u + ' | raw ' + s.raw.toFixed(2) + ' (kualitas ' + (s.at || 0).toFixed(2) + ' + engagement ' + (s.tp || 0).toFixed(2) + ') | ' + C.filter(c => s.an[c]).map(c => short[c] + ' ' + s.an[c].s).join(' ') + (s.dq ? ' | DQ' : '') + ' | x.com/i/status/' + s.tweet;
  const out = {};
  out.stats = 'Total ' + R.subs.length + ' | dievaluasi teks ' + T.length + ' | DQ ' + R.subs.filter(s => s.dq).length + '\n' +
    C.map(c => { const d = {}; T.forEach(s => { if (s.an[c]) d[s.an[c].s] = (d[s.an[c].s] || 0) + 1; }); return short[c] + ': ' + JSON.stringify(d); }).join('\n');
  const top = [...T].filter(s => !s.dq).sort((a, b) => b.raw - a.raw).slice(0, 10);
  out.top10 = top.map((s, i) => '#' + (i + 1) + ' ' + line(s) +
    '\n  OA: ' + head(s.an['Originality and Authenticity'] && s.an['Originality and Authenticity'].a, 450) +
    '\n  EP: ' + tail(s.an['Engagement Potential'] && s.an['Engagement Potential'].a, 350)).join('\n\n');
  out.angles = T.slice(0, 80).map(s => '- ' + head(s.an['Originality and Authenticity'] && s.an['Originality and Authenticity'].a, 230)).join('\n');
  const fails = T.filter(s => G.some(g => s.an[g] && s.an[g].s < 2)).slice(-20);
  out.gate_fails = fails.map(s => line(s) + '\n' + G.filter(g => s.an[g] && s.an[g].s < 2).map(g => '  ' + short[g] + ' ' + s.an[g].s + ': ' + tail(s.an[g].a, 320)).join('\n')).join('\n\n');
  const me = R.subs.filter(s => (s.u || '').toLowerCase() === (R.me || '').toLowerCase());
  out.mine = me.length ? me.map(s => line(s) + '\n' + C.filter(c => s.an[c] && s.an[c].s < s.an[c].m).map(c => '  ' + short[c] + ' ' + s.an[c].s + '/' + s.an[c].m + ': ' + tail(s.an[c].a, 450)).join('\n')).join('\n\n') : '(belum ada submission Anda di campaign ini)';
  out.urls = R.subs.map(s => '@' + s.u + ' | raw ' + s.raw.toFixed(2) + (s.dq ? ' | DQ' : '') + ' | https://x.com/i/status/' + s.tweet).join('\n') + '\n(buka tiap URL lalu tempel scripts/teks-post.js untuk teks utuh, simpan ke peserta.txt)';
  R.report = out;
  const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  document.body.innerHTML = '<article><pre style="white-space:pre-wrap">' + esc(Object.entries(out).map(([k, v]) => '##### ' + k.toUpperCase() + '\n' + v).join('\n\n')) + '</pre></article>';
  return 'report rendered';
})()
