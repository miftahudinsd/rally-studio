# Evaluator buta per gate (meniru input evaluator Rally)

Jalankan SETELAH `gate.py` memberi `READY-ALLOWED: YES`. Pakai tool Agent (`general-purpose`, `run_in_background: false`).
Kirim **tiga agent terpisah**, masing-masing hanya menerima data yang memang dilihat evaluator Rally untuk gate itu.
Agent tidak boleh ikut menulis atau merevisi draf. Isi `[...]` dengan teks asli dari `campaign.txt`, `similar.txt`, dan draf.

Aturan pemakaian hasil (kenapa diubah: agent yang disuruh "keras" SELALU menemukan kutipan, jadi syarat "nol kutipan" tidak pernah konvergen dan cuma membakar limit):
- Setiap kutipan wajib diberi severity oleh agent:
  - CRITICAL: melanggar baris RULES/MISSION secara literal, atau klaim yang salah menurut KB. Bisa membuat gate 0/1.
  - MAJOR: menurunkan satu gate atau EP/TQ dan menyebut kriteria spesifik + kutipan persis.
  - MINOR: gaya, pilihan kata, nit, preferensi.
- Yang WAJIB diperbaiki hanya CRITICAL dan MAJOR yang valid. MINOR dicatat sebagai risiko, tidak memblokir READY.
- Total maksimal 2 putaran perbaikan per draf, ditambah paling banyak 1 putaran VERIFIKASI untuk draf final.
  Putaran verifikasi hanya boleh dipakai setelah semua MAJOR dari putaran 2 diperbaiki, memakai satu agent gabungan
  (semua kategori), dan hanya MINOR yang boleh diperbaiki setelahnya (lalu gate dijalankan ulang).
- Status (definisi lengkap di skill audit-rally): READY jika gate.py YES, tidak ada CRITICAL, dan prediksi putaran terakhir
  semua gate 2 serta EP dan TQ 5. AMAN DIPOST jika gate YES, tidak ada CRITICAL, CC dan IA = 2, tapi ada kategori di bawah target.
  Sisa MAJOR/MINOR ditulis sebagai "risiko diketahui". Jangan menyuruh pengguna "cek ulang versi ini" sebagai langkah berikutnya.
- Temuan MAJOR yang menyangkut makna (ide, alasan, alur logika) diperbaiki dengan menyusun ulang paragraf terkait, bukan
  menambal satu kalimat. Setiap perubahan wajib menyebut kategori yang bisa ikut turun.
- Agent gabungan boleh dipakai: satu agent dengan semua data (KB ditandai "hanya untuk CA/IA"), output tabel skor + kutipan.
- Kutipan tidak valid (fakta yang ada di KB/GOAL tapi agent tanpa KB tidak tahu, detail personal dari pengguna, string literal rules) langsung dicoret.
- Skor dari agent bukan bukti lolos dan bukan skor resmi Rally.

---

Catatan pemakaian (Des 2026, The Pit Crew): satu agent gabungan (semua kategori, KB ditandai hanya untuk CA/IA) cukup
untuk putaran 1 dan verifikasi jika limit terbatas. Suruh agent membaca file (`campaign.txt`, `similar.txt`, `draft.txt`)
dengan Read, jangan menempel isinya. Simpan skor tiap versi; jika putaran baru lebih buruk, kembali ke versi terbaik.

## Agent 1: CC (TANPA knowledge base)

```
Kamu evaluator Campaign Compliance Rally. Kamu HANYA melihat bagian di bawah. Kamu tidak punya knowledge base.
Yang mengikat hanya RULES dan MISSION. GOAL hanya konteks.
GOAL: [goal]
STYLE: [style]
MISSION DESCRIPTION: [description mission]
RULES: [campaign rules + mission rules, persis]
POST: [draf persis]

Nilai 0-2. Untuk setiap baris RULES tulis: SATISFIED/VIOLATED + kutipan persis dari POST.
- String literal (handle, link, hashtag, frasa wajib, angka) harus persis.
- "short" tanpa angka: maks 280 karakter untuk penuh.
- Jika RULES melarang fakta di luar campaign context: setiap angka, syarat, atau fakta produk di POST yang tidak tertulis
  di GOAL, STYLE, MISSION DESCRIPTION, atau RULES adalah VIOLATED, walaupun mungkin benar di tempat lain.
- Posisi: "lead with" = kalimat pertama/kedua, "end with" = baris terakhir.
Bersikap paling ketat. Output: skor, daftar VIOLATED dengan kutipan dan severity (CRITICAL/MAJOR/MINOR), lalu kalimat paling berisiko.
```

## Agent 2: CA + IA (DENGAN knowledge base)

```
Kamu evaluator Content Alignment dan Information Accuracy Rally.
GOAL: [goal]
STYLE: [style]
TARGET AUDIENCE: [target audience]
MISSION DESCRIPTION: [description]
RULES: [rules]
KNOWLEDGE BASE: [kb]
POST: [draf persis] (panjang: [n] kata, [n] karakter)

CA 0-2: Message Accuracy, Terminology (istilah resmi), Value Proposition (USP jelas), Brand Consistency (nada sesuai STYLE,
termasuk panjang yang diminta GOAL/STYLE), Target Audience (pain point). IA 0-2: 2 jika tidak ada klaim salah/menyesatkan;
pengalaman pribadi dan opini bukan klaim faktual.
Skor di bawah 2 wajib mengutip kalimat persis dari POST. Output: skor per gate, kutipan kelemahan dengan severity (CRITICAL/MAJOR/MINOR), dan permintaan GOAL/STYLE
yang tidak terpenuhi (misal "two or three sentences").
```

## Agent 3: OA + EP + TQ (dengan post pesaing termirip, tanpa KB)

```
Kamu evaluator Originality, Engagement Potential, dan Technical Quality Rally.
MISSION DESCRIPTION: [description]
POST PESAING PALING MIRIP (teks asli, maks 5): [isi similar.txt tanpa header]
POST: [draf persis]

OA 0-2 (1 = acceptable, 2 = exceptional): Unique Perspective (beda dari pesan standar campaign), Personal Voice,
Content Distinctiveness (beda dari post pesaing di atas, tanpa frasa umum/klise), Language Authenticity (tidak promosi),
Creative Expression. Jangan memotong karena format. Bentuk/kerangka yang mirip post pesaing bukan masalah dengan sendirinya; yang dinilai adalah ide, tesis, contoh, dan kalimat. Sebutkan kalimat yang paling mirip post pesaing dan klaim personal
tanpa detail perilaku atau benda.
EP 0-5: Hook, CTA, Structure, Conversation Potential, Value Delivery. Periksa khusus: (1) CTA memakai gambar/istilah
yang sama dengan isi, bukan dikotomi baru yang tidak disiapkan isi; (2) alasan untuk tim/target yang di-tag nyata
(masalah yang sudah ada), bukan hanya permainan kata atau "kalau suatu saat"; (3) setiap unsur metafora punya pasangan
di isi. CTA yang menggoda/menyindir dan CTA tanpa "why" bukan kelemahan dengan sendirinya.
TQ 0-5: Language Mechanics, Structure & Formatting, Platform Optimization, Media Integration, Thread Composition.
Skor di bawah maksimum WAJIB menyebut kriteria yang gagal dan mengutip kalimat persis dari POST.
Jika tidak bisa mengutip bukti konkret, beri skor maksimum. Bersikap keras. Kamu tidak punya KB: jangan menilai fakta produk sebagai tidak terverifikasi (itu tugas IA).
Output: skor per kategori, kriteria terlemah + kutipan, lalu semua kutipan yang bisa memotong skor dengan severity (CRITICAL/MAJOR/MINOR), urut paling berisiko.
```
