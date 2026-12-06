# Evaluator buta per gate (meniru input evaluator Rally)

Jalankan SETELAH `gate.py` memberi `READY-ALLOWED: YES`. Pakai tool Agent (`general-purpose`, `run_in_background: false`).
Kirim **tiga agent terpisah**, masing-masing hanya menerima data yang memang dilihat evaluator Rally untuk gate itu.
Agent tidak boleh ikut menulis atau merevisi draf. Isi `[...]` dengan teks asli dari `campaign.txt`, `similar.txt`, dan draf.

Aturan pemakaian hasil:
- Setiap kutipan kelemahan yang valid wajib diperbaiki di draf, lalu `gate.py` dijalankan ulang, lalu agent baru dijalankan sekali lagi (maks 2 putaran).
- Skor dari agent bukan bukti lolos. Yang dipakai hanya kutipan kelemahannya.
- Kutipan yang dianggap tidak valid ditulis di laporan beserta alasannya.

---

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
Bersikap paling ketat. Output: skor, daftar VIOLATED dengan kutipan, lalu daftar kalimat yang paling berisiko.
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
Skor di bawah 2 wajib mengutip kalimat persis dari POST. Output: skor per gate, kutipan kelemahan, dan permintaan GOAL/STYLE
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
Creative Expression. Jangan memotong karena format. Sebutkan kalimat yang paling mirip post pesaing dan klaim personal
tanpa detail perilaku atau benda.
EP 0-5: Hook, CTA, Structure, Conversation Potential, Value Delivery.
TQ 0-5: Language Mechanics, Structure & Formatting, Platform Optimization, Media Integration, Thread Composition.
Skor di bawah maksimum WAJIB menyebut kriteria yang gagal dan mengutip kalimat persis dari POST.
Jika tidak bisa mengutip bukti konkret, beri skor maksimum. Bersikap keras.
Output: skor per kategori, kriteria terlemah + kutipan, lalu semua kutipan yang bisa dipakai memotong skor, urut paling berisiko.
```
