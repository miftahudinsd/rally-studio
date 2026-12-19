// Jalankan di halaman post X (x.com/<user>/status/<id> atau x.com/i/status/<id>) setelah halaman termuat.
// Mengembalikan "@handle | teks utuh post". Judul halaman X memuat teks post utuh; selector tweetText sering kosong
// dan halaman /quotes memotong teks ("Show more"), jadi keduanya tidak dipakai. Jika judul terpotong ("…"),
// pakai get_page_text: artikel pertama adalah post utamanya.
(() => {
  const handle = (location.pathname.split('/')[1] || '').replace(/^i$/, '?');
  const t = document.title.replace(/^\(\d+\)\s*/, '');
  const m = t.match(/^(.*?) (?:di|on) X: ["“]([\s\S]*?)["”]? \/ X$/);
  if (!m) return 'judul belum memuat teks post, tunggu 2-3 detik lalu jalankan lagi: ' + t.slice(0, 120);
  const cut = /…$/.test(m[2]) ? ' [TERPOTONG: lengkapi dengan get_page_text]' : '';
  return '@' + handle + ' (' + m[1] + ') | ' + m[2] + cut;
})()
