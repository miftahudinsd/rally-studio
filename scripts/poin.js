// Jalankan di halaman campaign setelah harvest.js (butuh window.RALLY). Opsional sebelum jalan:
//   window.TARGET = 4.5   // target skor per post dalam satuan "pts" post (raw, 321 pts = 3.21)
//   window.SORSA  = 1.15  // multiplier Sorsa akun yang akan posting (lihat baris "Engagement Integrity" di evaluasinya)
// Membedah poin tiap submission dan menghitung berapa yang bisa didapat dari tulisan vs dari engagement.
// Rumus empiris (diverifikasi di The Pit Crew, Des 2026, lihat skill scoring-system.md):
//   M      = 1 + 0.5 x (rata-rata 4 gate - 1)                  (gate 2/2/2/2 -> 1.5)
//   kualitas (atemporal) = M x (wEP x EP/5 + wTQ x TQ/5)        (bobot dari metricWeights)
//   engagement (temporal) = M x Sorsa x (EngagementScore + bagian Reply Quality)
//   raw (pts post) = kualitas + engagement ; poin leaderboard = 100 x raw^alpha ; hanya submission terbaik per akun yang dihitung
(() => {
  const R = window.RALLY;
  if (!R || !R.done) return 'jalankan harvest.js dulu';
  const d = R.campaign, w = d.metricWeights || [], alpha = Number(d.alpha || 1);
  const G = ['Content Alignment', 'Information Accuracy', 'Campaign Compliance', 'Originality and Authenticity'];
  const capQ = 1.5 * ((w[0] || 0) + (w[1] || 0));
  const rows = R.subs.filter(s => !s.dq && s.an['Content Alignment']).sort((a, b) => b.raw - a.raw).map(s => {
    const g = G.map(c => s.an[c] ? s.an[c].s : 0), M = 1 + 0.5 * (g.reduce((p, c) => p + c, 0) / 4 - 1);
    const es = s.an['Engagement Score'] ? s.an['Engagement Score'].s : 0;
    const ei = s.an['Engagement Integrity'] || {}, so = Number(((ei.a || '').match(/x([\d.]+)/) || [])[1] || 1);
    const qrPart = s.tp / M / so - es;
    return { s, M, es, so, qrPart, line: '@' + s.u + ' | raw ' + s.raw.toFixed(2) + ' = kualitas ' + s.at.toFixed(2) + ' + engagement ' + s.tp.toFixed(2) +
      ' | M ' + M.toFixed(3) + ' (gate ' + g.join('/') + ') | EP ' + (s.an['Engagement Potential'] || {}).s + ' TQ ' + (s.an['Technical Quality'] || {}).s + ' RQ ' + (s.an['Reply Quality'] || {}).s +
      ' | ES ' + es + ' x Sorsa ' + so + ' + bagian RQ ~' + qrPart.toFixed(2) + ' | likes ' + ((s.an.Likes || {}).s || 0) + ', imp ' + Math.round((s.an.Impressions || {}).s || 0) +
      ' | papan ' + Math.round(100 * Math.pow(s.raw, alpha)) };
  });
  const best = {}; rows.forEach(r => { if (!best[r.s.u]) best[r.s.u] = r; });
  const T = Number(window.TARGET || 0), so = Number(window.SORSA || (rows.find(r => r.s.u.toLowerCase() === String(R.me).toLowerCase()) || {}).so || 1);
  const maxES = Math.max(0, ...rows.map(r => r.es));
  let tgt = '';
  if (T) {
    const needEng = T - capQ, needES = needEng / (1.5 * so) - 0.18;
    tgt = 'TARGET ' + T.toFixed(2) + ' (papan ' + Math.round(100 * Math.pow(T, alpha)) + '): tulisan maksimal ' + capQ.toFixed(2) + ', sisa ' + needEng.toFixed(2) +
      ' harus dari engagement -> Engagement Score yang dibutuhkan ~' + needES.toFixed(2) + ' dengan Sorsa x' + so + ' dan RQ 5. ES tertinggi di campaign ini: ' + maxES +
      (needES > maxES ? ' -> target butuh engagement di atas semua peserta saat ini (tulisan saja tidak cukup)' : ' -> bisa dicapai jika engagement setara peserta teratas');
  }
  const out = 'PLAFON TULISAN (semua gate 2, EP 5, TQ 5): ' + capQ.toFixed(2) + ' | alpha ' + alpha + ' | bobot ' + JSON.stringify(w) +
    '\nSetiap gate yang turun 1 poin memotong M 0.125, dan M mengalikan kualitas DAN engagement.\n' + (tgt ? tgt + '\n' : '') +
    '\nPER SUBMISSION (urut raw):\n' + rows.map(r => r.line).join('\n') +
    '\n\nHanya submission terbaik per akun yang masuk papan (cek: akun dengan >1 submission).';
  document.body.innerHTML = '<article><pre style="white-space:pre-wrap">' + out.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c])) + '</pre></article>';
  return 'poin rendered';
})()
