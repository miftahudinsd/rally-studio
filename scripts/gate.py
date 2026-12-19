#!/usr/bin/env python3
"""Rally READY gate: satu-satunya penentu status READY.

Pakai:
  python3 gate.py campaign.txt draft.txt [--mission N] [--similar similar.txt] [--answers answers.txt]

campaign.txt : teks brief hasil scripts/harvest.js (get_page_text), disimpan apa adanya.
draft.txt    : draf persis. Thread: pisahkan tiap post dengan baris '---'.
similar.txt  : baris pertama '# dicek: <ISO waktu> | submissions: <n>', lalu teks asli post pesaing terdekat dipisah '---'.
answers.txt  : jawaban butir MANUAL, satu per baris: 'M3 | <kutipan persis dari draf>' (atau 'P1 | pengguna: ...' / 'P1 | umum: ...' / 'P1 | publik: ...' / 'P1 | hipotetis'). Mission yang meminta pengalaman nyata butuh 'LIVED | pengguna: <detail>'.

Output: kontrak brief, semua cek, lalu 'READY-ALLOWED: YES' atau 'READY-ALLOWED: NO' + daftar penyebab.
Aturan: hanya YES yang boleh diberi status READY. Tidak ada pengecualian lisan.
"""
import re, sys, math, argparse, collections, unicodedata, datetime

ap = argparse.ArgumentParser()
ap.add_argument("campaign"); ap.add_argument("draft")
ap.add_argument("--mission", type=int, default=1, help="nomor mission (1 = pertama)")
ap.add_argument("--similar"); ap.add_argument("--answers")
ap.add_argument("--kemiripan", help="output get_page_text dari kemiripan.js (bagian 2 dipakai)")
A = ap.parse_args()

camp = open(A.campaign, encoding="utf-8").read()
draft = open(A.draft, encoding="utf-8").read().strip("\n")
posts = [p.strip("\n") for p in re.split(r"\n-{3,}\n", draft)] if re.search(r"\n-{3,}\n", draft) else [draft]
flat = "\n".join(posts)
dl = flat.lower()
answers = {}
if A.answers:
    for line in open(A.answers, encoding="utf-8"):
        if "|" in line:
            k, v = line.split("|", 1)
            answers[k.strip().upper()] = v.strip()

# ---------- parse campaign.txt ----------
SEC = r"^(GOAL|STYLE|CAMPAIGN RULES|TARGET AUDIENCE|DESCRIPTION|RULES|VIDEO RULES|# KNOWLEDGE BASE)\s*$"
missions, top, cur, curm = [], collections.defaultdict(list), "HEADER", None
for line in camp.split("\n"):
    s = line.strip()
    if s.startswith("## MISSION:"):
        curm = {"title": s[11:].strip(), "DESCRIPTION": [], "RULES": [], "META": []}
        missions.append(curm); cur = "META"; continue
    m = re.match(SEC, s)
    if m:
        cur = m.group(1).lstrip("# ")
        if cur == "KNOWLEDGE BASE":
            curm = None
        continue
    if curm is not None and cur in ("DESCRIPTION", "RULES", "META", "VIDEO RULES"):
        curm.setdefault(cur, []).append(line)
    else:
        top[cur].append(line)
T = {k: "\n".join(v).strip() for k, v in top.items()}
clean = lambda x: "" if x.strip().lower() in ("null", "none", "undefined") else x.strip()
goal, style, aud, crules, kb = (clean(T.get(k, "")) for k in ("GOAL", "STYLE", "TARGET AUDIENCE", "CAMPAIGN RULES", "KNOWLEDGE BASE"))
if not missions:
    sys.exit("campaign.txt tidak berisi '## MISSION:'. Simpan output harvest.js apa adanya.")
if A.mission > len(missions):
    sys.exit(f"Mission {A.mission} tidak ada. Mission tersedia: " + "; ".join(f"{i+1}. {m['title']}" for i, m in enumerate(missions)))
M = missions[A.mission - 1]
desc, mrules = clean("\n".join(M["DESCRIPTION"])), clean("\n".join(M["RULES"]))
meta = "\n".join(M["META"])
subs_n = int((re.search(r"Submissions terbaca:\s*(\d+)", camp) or [0, 0])[1])
rules_txt = "\n".join(x for x in (crules, mrules) if x)
ctx = "\n".join((goal, style, desc, rules_txt))          # yang dilihat evaluator CC
ctxl = ctx.lower()
brief_all = "\n".join((goal, style, desc, rules_txt, kb)).lower()

STOP = set("a an the and or but if of to in on for with at by from as is are was were be been being it its this that these those i you we they he she my your our their me us them not no do does did have has had will would can could should just so than then there here what which who when where why how all any more most some such very also into about over out up down only own same too s t don now get got like one it's i'm i've don't".split())
W = lambda t: re.findall(r"\$?\d[\d,.]*%?[a-z]?|[a-z$'][a-z0-9$'-]*", t.lower())
tok = lambda t: [w for w in W(t) if w not in STOP and len(w) > 2]
URL = re.compile(r"(?:https?://|www\.)[^\s)\]\"'”>,]+|\b[a-z0-9-]+\.(?:fun|com|xyz|io|app|org|net|ai|gg|so|co|finance|network)(?:/[^\s)\]\"'”>,]*)?", re.I)
QUOTE = re.compile(r"[\"“]([^\"”\n]{2,160})[\"”]")

def xlen(s):
    s2 = URL.sub("\x00", s)
    return sum(23 if c == "\x00" else 2 if (unicodedata.east_asian_width(c) in "WF" or ord(c) > 0xFFFF) else 1 for c in s2)
def sentences(s):
    return [x for x in re.split(r"(?<=[.!?])\s+|\n+", s) if re.search(r"[A-Za-z]{2}", x)]
nwords = len(re.findall(r"\S+", flat))
lines = [l for l in flat.split("\n") if l.strip()]
first, last = (lines[0].strip(), lines[-1].strip()) if lines else ("", "")

block, manual, info = [], [], []   # block = penyebab NO
def B(msg): block.append(msg)
mid = [0]
alias = {}   # nama stabil (USP, PAIN, URUTAN, FITUR) -> nomor M, karena nomor M bisa bergeser saat draf berubah
def MAN(msg, early=False, kind="quote", key=None):
    mid[0] += 1
    k = f"M{mid[0]}"
    manual.append((k, msg, early, kind))
    if key: alias[k] = key
    return k

# ---------- 1. KONTRAK BRIEF ----------
neg_re = re.compile(r"\b(no|not|don'?t|do not|never|avoid|without|must not|cannot|can't)\b", re.I)
rule_lines = [l.strip(" -•*\t") for l in re.split(r"\n", rules_txt) if len(l.strip(" -•*\t")) > 3]
pref = "\n".join((goal, style, desc))
ctx_only = bool(re.search(r"not in the campaign (context|material)|outside the campaign|not in the (brief|campaign)|only (use |state )?(facts|claims|information) (from|in)|anything about [\w@ ]+ that is not in", rules_txt, re.I))
# panjang: angka di rules lebih dulu, lalu permintaan kualitatif di goal/style/description/rules
max_chars = min([int(n.replace(",", "")) for n, u in re.findall(r"(?:max(?:imum)?|under|below|no more than|up to|at most|less than|within|≤)\s*(\d[\d,]*)\s*(char)", rules_txt.lower())] or [10**6])
max_words = min([int(n.replace(",", "")) for n, u in re.findall(r"(?:max(?:imum)?|under|below|no more than|up to|at most|less than|within|≤)\s*(\d[\d,]*)\s*(word)", rules_txt.lower())] or [10**6])
min_words = max([int(n.replace(",", "")) for n, u in re.findall(r"(?:at least|minimum|min\.?|more than|over)\s*(\d[\d,]*)\s*(word)", rules_txt.lower())] or [0])
NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}
max_sent = None
m = re.search(r"\b(one|two|three|four|five|[1-5])(?:\s*(?:or|to|-)\s*(two|three|four|five|[2-5]))?\s+(?:short\s+)?sentences?\b", (pref + "\n" + rules_txt).lower())
if m:
    max_sent = NUMW[m.group(2) or m.group(1)]
if re.search(r"one[- ]liner|single line|one line|single sentence|one sentence", (pref + "\n" + rules_txt).lower()):
    max_sent = 1
longform = bool(re.search(r"long[- ]?form|\bthread\b(?!.{0,15}not)", (desc + "\n" + rules_txt).lower())) and not re.search(r"not a thread|no threads?", rules_txt.lower())
# hanya permintaan panjang POST yang dihitung; "short sentences/lines" (gaya kalimat) dan kata "brief" sebagai nama dokumen tidak
short_req = bool(re.search(r"short (?:post|tweet|text|take|and|beats long|is better|wins)|keep it (?:short|brief|tight)|\bbe brief\b|\bconcise\b|\bpunchy\b|short[- ]form", (pref + "\n" + rules_txt).lower())) and not longform
# Urutan sumber batas panjang: angka di rules > jumlah kalimat di brief > kata "short/punchy/concise" di brief > default skill.
rules_has_limit = max_words < 10**6 or max_chars < 10**6
len_source = "rules (angka)" if rules_has_limit else None
if not rules_has_limit:
    if max_sent is not None:
        max_words = 25 * max_sent + 10; len_source = f"brief ({max_sent} kalimat)"
    elif short_req:
        max_words = 90; len_source = "brief (short/punchy/concise)"
    elif not longform:
        max_words = 300; len_source = "default skill (brief tidak menyebut panjang)"
    else:
        len_source = "brief (longform)"
if re.search(r"\b(must be |keep (?:it|the post) |be )short\b|\bshort post\b", rules_txt.lower()) and not re.search(r"\d+\s*(char|word)", rules_txt.lower()):
    max_chars = min(max_chars, 280)   # default CC untuk "short" tanpa angka
english = bool(re.search(r"english only|in english|must be (written )?in english", (pref + "\n" + rules_txt).lower()))

C = []
C.append(f"Mission: {M['title']}  ({meta.strip().splitlines()[0] if meta.strip() else ''})")
C.append(f"Sumber fakta: {'HANYA goal/style/description/rules (rules melarang fakta di luar campaign context; KB tidak dilihat evaluator CC)' if ctx_only else 'KB boleh dipakai, kutip persis'}")
C.append(f"Panjang [{len_source}]: maks {max_words if max_words < 10**6 else '-'} kata" + (f", maks {max_sent} kalimat (dari brief)" if max_sent else "") + (f", maks {max_chars} karakter X" if max_chars < 10**6 else "") + (f", min {min_words} kata" if min_words else "") + (", LONGFORM diminta" if longform else ""))
C.append(f"Bahasa: {'Inggris saja' if english else 'ikuti rules'}")
C.append("Baris rules (semua mengikat CC):")
for i, rl in enumerate(rule_lines, 1):
    C.append(f"  R{i}. {rl}")
C.append("Style (dinilai di CA): " + (style or "-"))
C.append("Target audience: " + (aud or "-"))

kb_only_nums, kb_only_terms = [], []
if ctx_only:
    for n in sorted(set(x.rstrip(".,") for x in re.findall(r"\$?\d[\d,.]*\s?%?(?:[MKB]\b|million|billion|k\b)?", flat) if x.strip(".,"))):
        if n.lower().replace(" ", "") not in ctxl.replace(" ", ""):
            kb_only_nums.append(n)
    ctx_stems = {w[:5] for w in tok(ctx)}
    kb_stems = {w[:5] for w in tok(kb)}
    COMMON = set("after before means keeps makes takes gives every month months people still never always really thing things while where which their there these those other first again since until about would could should being doing going getting coins coin token tokens trade trades trading launch launches creator creators community communities".split())
    for w in dict.fromkeys(tok(flat)):
        if len(w) > 4 and w not in COMMON and w[:5] in kb_stems and w[:5] not in ctx_stems and not w.startswith("@"):
            kb_only_terms.append(w)
    if kb_only_nums: B("Angka hanya-KB (dilarang rules konteks): " + ", ".join(kb_only_nums))
    if kb_only_terms: B("Istilah/fakta hanya-KB (dilarang rules konteks): " + ", ".join(kb_only_terms[:20]))
else:
    for n in sorted(set(x.rstrip(".,") for x in re.findall(r"\$?\d[\d,.]*%?", flat) if x.strip(".,"))):
        if n.lower() not in brief_all and not re.fullmatch(r"\d", n):
            MAN(f"angka {n} tidak ada di brief/KB → tulis sumbernya ('pengguna: ...') atau hapus", kind="source")

kb_only_nums_pre, kb_only_terms_pre = kb_only_nums, kb_only_terms
# ---------- 2. CEK SETIAP BARIS RULES ----------
R = []
end_re = [None]
for i, rl in enumerate(rule_lines, 1):
    low = rl.lower(); neg = bool(neg_re.search(low)); res = []
    for h in re.findall(r"@[A-Za-z0-9_]{2,}", rl):
        if neg and re.search(r"start|begin|open", low):
            ok = not flat.lstrip().startswith("@")
            res.append(("OK" if ok else "GAGAL", f"tidak diawali mention"))
        elif neg:
            res.append(("GAGAL" if h.lower() in dl else "OK", f"{h} dilarang"))
        else:
            res.append(("OK", f"{h} persis") if h in flat else ("GAGAL", f"{h} ada tapi kapital beda, tulis persis {h}") if h.lower() in dl else ("GAGAL", f"{h} tidak ada"))
    for u in URL.findall(rl):
        u = u.rstrip(".")
        if neg:
            res.append(("GAGAL" if u.lower() in dl else "OK", f"URL {u} dilarang"))
        elif re.search(r"\b(quote|reply|replies|retweet|repost)\b", low) and re.search(r"(x|twitter)\.com/[^/\s]+/status/\d+", u):
            # quote/reply tidak menaruh URL di teks; relasinya dicek dari metadata saat post
            res.append(("OK", f"relasi quote/reply ke {u} dicek dari metadata (bukan teks)"))
        else:
            res.append(("OK", f"URL {u} persis") if u in flat else ("GAGAL", f"URL {u} tidak persis/tidak ada"))
    for tg in re.findall(r"(?<![\w])[#$][A-Za-z][A-Za-z0-9_]+", rl):
        res.append((("GAGAL" if tg.lower() in dl else "OK") if neg else ("OK" if tg in flat else "GAGAL"), f"{tg}"))
    for q in QUOTE.findall(rl):
        if re.search(r"end(s)? with|final line|last line|sign.?off|close with", low):
            res.append(("OK" if last.lower().rstrip(".!").endswith(q.lower().rstrip(".!")) else "GAGAL", f"baris terakhir = \"{q}\""))
        elif re.search(r"start(s)? with|begin with|open with|first line", low) and not neg:
            res.append(("OK" if first.lower().startswith(q.lower()) else "GAGAL", f"baris pertama = \"{q}\""))
        elif neg:
            res.append(("GAGAL" if q.lower() in dl else "OK", f"frasa terlarang \"{q}\""))
        else:
            res.append(("OK" if q.lower() in dl else "GAGAL", f"frasa wajib \"{q}\" persis"))
    for n, u in re.findall(r"(?:max(?:imum)?|under|below|no more than|up to|at most|less than|within|≤)\s*(\d[\d,]*)\s*(char|word)", low):
        v = xlen(flat) if u == "char" else nwords
        res.append(("OK" if v <= int(n.replace(",", "")) else "GAGAL", f"maks {n} {u}: {v}"))
    for n, u in re.findall(r"(?:at least|minimum|min\.?)\s*(\d[\d,]*)\s*(char|word)", low):
        v = xlen(flat) if u == "char" else nwords
        res.append(("OK" if v >= int(n.replace(",", "")) else "GAGAL", f"min {n} {u}: {v}"))
    if re.search(r"em.?dash|—", low):
        res.append(("GAGAL" if "—" in flat else "OK", "tanpa em dash"))
    if neg and re.search(r"\b(start|begin|open)\b", low) and re.search(r"mention|hashtag|@", low):
        res.append(("GAGAL" if flat.lstrip()[:1] in "@#" else "OK", "tidak diawali mention/hashtag"))
    if re.search(r"\btag\b.*@|\bwith their @", low) and not neg:
        req = {h.lower() for h in re.findall(r"@[A-Za-z0-9_]{2,}", rules_txt)}
        others = [h for h in re.findall(r"@[A-Za-z0-9_]{2,}", flat) if h.lower() not in req]
        res.append(("OK" if others else "GAGAL", "tag kreator lain: " + (", ".join(others) if others else "tidak ada")))
    if "hashtag" in low and neg and not re.search(r"\b(start|begin|open)\b", low):
        res.append(("GAGAL" if re.search(r"(?<![\w&])#[A-Za-z]", flat) else "OK", "tanpa hashtag"))
    if "emoji" in low and neg:
        res.append(("GAGAL" if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", flat) else "OK", "tanpa emoji"))
    if re.search(r"not a thread|one post|single post|single tweet", low):
        res.append(("OK" if len(posts) == 1 else "GAGAL", "satu post, bukan thread"))
    if re.search(r"\bhype\b", low):
        H = re.findall(r"\b(moon\w*|lfg|gem|100x|10x|1000x|massive|insane|huge|explod\w*|revolution\w*|game.?chang\w*|don'?t miss|ape in|bullish af|to the moon|life.?changing|next big|incredible|amazing)\b|🚀|🔥|💎", flat, re.I)
        res.append(("GAGAL" if H else "OK", "tanpa kata hype" + (": " + ", ".join(sorted(set(H))) if H else "")))
    if re.search(r"predict|promise|guarantee", low) and neg:
        P = re.findall(r"\b(will (?:go|be worth|reach|pump|moon|10x|rise|grow|hit)\w*|guarantee\w*|promis\w*|always goes up|can'?t lose|risk.?free|sure thing|price will|easy money)\b", flat, re.I)
        res.append(("GAGAL" if P else "OK", "tanpa janji/prediksi" + (": " + ", ".join(P) if P else "")))
    m = re.search(r"(?:at least one|one of(?: these)?|include (?:a|one)|explain (?:at least )?one)[^:]*:\s*(.+)$", rl, re.I)
    if m:
        opts = [o.strip(" .") for o in re.split(r",\s+|\s+or\s+", m.group(1)) if o.strip(" .")]
        hits = []
        for o in opts:
            ow = [w for w in tok(o) if len(w) > 3]
            nums = re.findall(r"\$?\d[\d,.]*%?", o)
            if (nums and nums[0].lower() in dl) or (ow and sum(w in dl for w in ow) >= max(1, math.ceil(len(ow) * 0.6))):
                hits.append(o)
        res.append(("OK" if hits else "GAGAL", "minimal satu dari daftar: " + ("; ".join(hits) if hits else "tidak ada, pakai kata-kata persis salah satu opsi")))
    ex = re.search(r"(?:for example|e\.g\.|like|such as)[,:]?\s+(.+?)\s*$", rl, re.I)
    endrule = re.search(r"\bend(s)? with\b|\bsign (?:off )?with\b|\bclose with\b", low)
    if endrule and ex and re.search(r"\d", ex.group(1)):
        pat = re.escape(ex.group(1).strip(" .\"'")).replace(r"\ ", r"\s+")
        pat = re.sub(r"\d+", r"\\d+", pat)
        end_re[0] = re.compile(pat + r"\.?$", re.I)
        res.append(("OK" if end_re[0].search(last) else "GAGAL", f"baris terakhir sesuai pola \"{ex.group(1).strip()}\" (angka disesuaikan): {last[:50]!r}"))
    elif re.search(r"\bend(s)? with\b|\bclose with\b|must point to an action|call to action", low) and not QUOTE.search(rl):
        acts = re.findall(r"(trade|launch|join|try|visit|sign up|follow|use|swap|stake|mint|play|invite|bring|climb|download|apply|register|read)\w*", low)
        tail = " ".join(lines[-2:]).lower()
        ok = [a for a in set(acts) if a in tail]
        res.append(("OK" if ok else "GAGAL", "ajakan di 2 baris terakhir memakai kata kerja rules: " + (", ".join(ok) if ok else "tidak ada (" + ", ".join(sorted(set(acts))) + ")")))
    if re.search(r"\bexplain|describe\b", low):
        mm = re.search(r"(?:explain|describe)s?\b[^:]*:\s*(.+)$", rl, re.I)
        if mm and not re.search(r"at least one|one of", low):
            need = [w for w in set(tok(mm.group(1))) if len(w) > 3]
            got = [w for w in need if w in dl]
            res.append(("OK" if len(got) >= math.ceil(len(need) * 0.7) else "GAGAL", f"isi penjelasan wajib {len(got)}/{len(need)} kata kunci" + ("" if len(got) >= math.ceil(len(need) * 0.7) else "; kurang: " + ", ".join(sorted(set(need) - set(got))))))
    # tagline / kalimat wajib: "its line, X" atau "say X"
    mt = re.search(r"(?:its line|tagline|the line|and say|say that|saying)[,:]?\s+(.+)$", rl, re.I)
    if mt:
        line_req = mt.group(1).strip(" .")
        before = rl[:mt.start()].lower()
        if re.search(r"(don'?t|do not|never|not|avoid|no)\s*(\w+\s*){0,2}$", before):
            # "do not say that X or that Y" = larangan, bukan kalimat wajib
            banned = [x.strip(" .\"'").lower() for x in re.split(r",?\s+or\s+(?:that\s+)?|,\s+", line_req) if len(x.strip(" .")) > 3]
            hit = [x for x in banned if x in dl]
            res.append(("GAGAL" if hit else "OK", "klaim terlarang: " + ("; ".join(hit) if hit else "tidak muncul persis di draf (cek makna lewat IA)")))
        else:
            res.append(("OK" if line_req.lower() in dl else "GAGAL", f"kalimat wajib persis: \"{line_req}\""))
    if re.search(r"campaign context|campaign material", low):
        res.append(("OK" if ctx_only and not (kb_only_nums_pre or kb_only_terms_pre) else "OK", "dicek di bagian sumber fakta"))
    if re.search(r"own words|own voice", low):
        res.append(("OK", "dinilai lewat OA dan kemiripan"))
    lead = bool(re.search(r"\b(lead|open|start|begin)s? with\b", low))
    if neg and not res and not lead:
        body = re.sub(r"^(don'?t|do not|never|avoid|no)\s+(\w+\s+)?", "", rl.split(":")[0], flags=re.I)
        phrases = [x.strip(" .").lower() for x in re.split(r",|\bor\b|\band\b", body) if len(x.strip(" .")) > 2]
        hit = [x for x in phrases if x in dl]
        res.append(("OK", "larangan: kata kunci tidak muncul di draf") if not hit else ("MANUAL", "kata larangan muncul di draf: " + ", ".join(hit)))
    # yang tidak bisa dicek mesin -> MANUAL dengan kutipan
    needs_manual = (not res) or lead or any(s_ == "MANUAL" for s_, _ in res)
    if re.search(r"\bquote|reply|retweet|repost|image|screenshot|media|video|picture|card\b", low):
        info.append(f"R{i} dicek dari metadata saat post (quote/reply/media): ingatkan pengguna.")
    st = "GAGAL" if any(s == "GAGAL" for s, _ in res) else "OK"
    R.append((i, rl, st, res))
    if st == "GAGAL":
        B(f"R{i} GAGAL: " + "; ".join(t for s, t in res if s == "GAGAL"))
    if needs_manual and st != "GAGAL":
        k = MAN(f"R{i} \"{rl[:120]}\" → kutip kalimat draf yang memenuhinya" + (" (wajib di 2 kalimat pertama)" if lead else ""), lead)

# ---------- 3. KONTRAK: panjang, bahasa, sumber fakta ----------
if nwords > max_words: B(f"Panjang {nwords} kata > maks {max_words} dari brief")
if nwords < min_words: B(f"Panjang {nwords} kata < min {min_words}")
ns = len(sentences(flat))
if max_sent and ns > max_sent + 1: B(f"{ns} kalimat > {max_sent} kalimat yang diminta brief (+1 toleransi untuk ajakan)")
if xlen(flat) > max_chars: B(f"{xlen(flat)} karakter X > maks {max_chars}")
if longform and xlen(flat) <= 280 and len(posts) == 1: B("Longform diminta tapi draf ≤280 karakter")
if english and len(re.findall(r"[^\x00-\x7F’‘“”•—–…$€%]", flat)) > 3: B("Bahasa Inggris diminta, ada karakter non-Inggris")

# ---------- 4. MEKANIS / TQ ----------
for pi, p in enumerate(posts, 1):
    tag = f"[post {pi}] " if len(posts) > 1 else ""
    pls = p.split("\n"); paras = [x for x in re.split(r"\n\s*\n", p) if x.strip()]
    checks = [
        ("em dash (—)", "—" in p and re.search(r"em.?dash", rules_txt, re.I)),
        ("diawali @ atau #", p.lstrip()[:1] in "@#"),
        ("spasi sebelum tanda baca", re.search(r"\w [,.;:!?](?:\s|$)", p)),
        # autocomplete X menyisipkan spasi setelah mention ("@EVEDEX ," -> TQ 4, 2x): susun kalimat agar mention diikuti kata
        ("mention langsung diikuti tanda baca (autocomplete X menyisipkan spasi)", re.search(r"@\w+[,.;:!?]", p)),
        ("titik ganda", re.search(r"(?<!\.)\.\.(?!\.)", p)),
        ("URL media mentah", re.search(r"pbs\.twimg|t\.co/", p)),
        ("markdown", re.search(r"\*\*|__|^#{1,6} ", p, re.M)),
        ("titik dua menempel ke URL", re.search(r":(?:https?://)", p)),
        ("huruf kecil di awal post", p.lstrip()[:1].islower()),
        ("huruf kecil di awal kalimat/paragraf", re.search(r"(?:[.!?]\s+|\n\s*)(?!https?:|www\.|@)[a-z]", p)),
        ("'i' kecil sebagai kata ganti", re.search(r"(?<![\w'/.])i(?![\w'/.])", p)),
        ("tanpa tanda baca di akhir", not re.search(r"[.!?)\"'”]\s*$", pls[-1]) and not URL.search(pls[-1]) and not re.search(r"@\w+\s*$", pls[-1]) and not (end_re[0] and end_re[0].search(pls[-1].strip()))),
        ("lebih dari 1 tanda tanya di paragraf terakhir", paras and paras[-1].count("?") > 2),
        ("frasa klise", re.search(r"in today's|game.?changer|delve|testament to|it's not just|not just .{1,40}, it's|unlock|revolutioni[sz]e|seamless(ly)?|landscape|let that sink in|here's the thing", p, re.I)),
        ("pivot brand ('That's why @')", re.search(r"that(?:'s| is) (?:exactly )?why @", p, re.I)),
        ("kurung placeholder", re.search(r"\[[^\]]*\]|\{[^}]*\}", p)),
        ("baris label ('Why ...:')", re.search(r"^[A-Z][^\n]{0,40}:\s*$", p, re.M)),
        ("URL menempel tanda baca", re.search(r"https?://\S*[,;]\S*", p)),
        ("pembuka pengumuman ('Just...', 'My top', 'gm')", re.search(r"^(just |my [\w ]{0,20}top|today i|so i |here'?s my|gm\b|hello|hi |hey )", p.lstrip(), re.I)),
        ("baris pertama berisi mention", "@" in pls[0]),
        ("bullet '>'", re.search(r"^\s*>", p, re.M)),
        ("trailing space / spasi ganda", any(l != l.rstrip() for l in pls) or "  " in p.replace("\n", "")),
    ]
    for name, hit in checks:
        if hit: B(f"{tag}TQ/mekanis: {name}")
    if re.search(r"Day \d+ on Rally", p) and not re.search(r"Day \d+ on Rally\.?\s*$", p):
        B(f"{tag}baris streak bukan baris terakhir")
    for j, para in enumerate(paras, 1):
        tech = set()
        for sent in re.split(r"(?<=[.!?:])\s+", para):
            toks = re.findall(r"@?[A-Za-z][\w.-]*|\d+(?:\.\d+)?x", sent)
            for k2, t in enumerate(toks):
                if t.startswith("@") or t in ("I", "I'm", "I've", "I'd"): continue
                if (k2 > 0 and t[0].isupper()) or re.search(r"[a-z][A-Z]|[A-Z]{2,}|\d", t): tech.add(t.rstrip(".,"))
        if len(tech) >= 5: B(f"{tag}paragraf {j}: {len(tech)} istilah/nama sekaligus (jargon cluster): {sorted(tech)[:8]}")
if flat.count("?") == 0 and not (max_sent == 1):
    B("Tidak ada pertanyaan/ajakan diskusi (CTA lemah = EP 4 terbanyak)")
if len(re.findall(r"\?", "\n".join(re.split(r"\n\s*\n", flat)[-2:]))) > 2:
    B("Lebih dari 2 pertanyaan di penutup")

# ---------- 5. OA: kosakata brief ----------
rule_vocab = set(tok(rules_txt)) | set(w[:5] for w in tok(rules_txt))
bt = set(tok("\n".join((goal, desc, kb)))) - set(tok(rules_txt))
ht = [w for w in tok(flat[:1000]) if w not in rule_vocab and w[:5] not in rule_vocab]; ov = [w for w in ht if w in bt]
ratio = 100 * len(ov) / max(1, len(ht))
def grams(ws, n=3): return {" ".join(ws[i:i+n]) for i in range(len(ws) - n + 1)}
dw = W(flat)
shared = sorted(g for g in grams(dw) & grams(W("\n".join((goal, desc, kb, rules_txt)))) if not all(x in STOP for x in g.split()))
rg = grams(W(rules_txt))
s_brief = [g for g in shared if g not in rg]
if ratio > 45: B(f"Kosakata goal/description/KB (di luar kata wajib rules) di 1.000 karakter pertama {ratio:.0f}% (>45%): ganti kata isi dengan bahasa dan detail sendiri")
if len(s_brief) > 6: B(f"{len(s_brief)} frasa 3 kata sama persis dengan goal/description/KB (>6): " + "; ".join(s_brief[:12]))

# ---------- 6. OA: kemiripan pesaing ----------
sim_note = ""
if subs_n > 0:
    if not A.similar:
        B(f"Campaign punya {subs_n} submission tapi --similar tidak diberikan: jalankan scripts/kemiripan.js lalu simpan teks asli post terdekat ke similar.txt")
    else:
        st = open(A.similar, encoding="utf-8").read()
        hdr = re.search(r"#\s*dicek:\s*([0-9T:\-+. ]+)", st)
        if not hdr:
            B("similar.txt tanpa header '# dicek: <ISO waktu> | submissions: <n>'")
        else:
            try:
                t0 = datetime.datetime.fromisoformat(hdr.group(1).strip())
                if t0.tzinfo is None: t0 = t0.replace(tzinfo=datetime.timezone.utc)
                age = (datetime.datetime.now(datetime.timezone.utc) - t0).total_seconds() / 3600
                sim_note = f"data kemiripan berumur {age:.1f} jam"
                if age > 6: B(f"Data kemiripan berumur {age:.1f} jam (>6): ulangi kemiripan.js dan baca post baru")
            except ValueError:
                B("Format waktu di header similar.txt tidak terbaca (pakai ISO, misal 2026-12-07T01:30+07:00)")
        sp = [p.strip() for p in re.split(r"\n-{3,}\n", re.sub(r"^#.*\n", "", st)) if p.strip()]
        if len(sp) < 3: B(f"similar.txt hanya {len(sp)} post (minimal 3 post terdekat)")
        docs = [tok(flat[:1000])] + [tok(p[:1000]) for p in sp]
        df = collections.Counter(w for d in docs for w in set(d)); N = len(docs)
        vec = lambda d: {w: (1 + math.log(c)) * math.log((N + 1) / (df[w] + 0.5)) for w, c in collections.Counter(d).items()}
        def cos(a, b):
            n = sum(a[w] * b.get(w, 0) for w in a); x = math.sqrt(sum(v*v for v in a.values())); y = math.sqrt(sum(v*v for v in b.values()))
            return n / (x * y) if x and y else 0
        V = [vec(d) for d in docs]
        for i, p in enumerate(sp, 1):
            c = cos(V[0], V[i])
            sh = [g for g in grams(dw) & grams(W(p)) if g not in rg and not all(x in STOP for x in g.split())]
            info.append(f"pesaing #{i}: kemiripan {c:.2f}, frasa sama {len(sh)} | {p.splitlines()[0][:70]!r}")
            if c >= 0.35: B(f"Kemiripan {c:.2f} (≥0.35) dengan pesaing #{i}: {p.splitlines()[0][:60]!r}")
            if len(sh) >= 4: B(f"{len(sh)} frasa sama dengan pesaing #{i}: " + "; ".join(sorted(sh)[:6]))

# ---------- 6b. kalimat draf vs kutipan asli pesaing (kemiripan.js bagian 2) ----------
if subs_n > 0:
    if not A.kemiripan:
        B("--kemiripan tidak diberikan: simpan output kemiripan.js (get_page_text) ke kemiripan.txt")
    else:
        kt = open(A.kemiripan, encoding="utf-8").read()
        required = [h.lower() for h in re.findall(r"@[A-Za-z0-9_]{2,}", rules_txt)]
        tagl = [m.group(1).strip(" .").lower() for m in re.finditer(r"(?:its line|tagline|the line|and say|say that|saying)[,:]?\s+(.+)$", rules_txt, re.I | re.M)]
        acts = set(re.findall(r"(trade|launch|join|try|visit|follow|invite|bring|climb|download|apply|register)", rules_txt.lower()))
        n_checked = 0
        for blk in re.split(r"\n(?=DRAF: )", kt):
            m = re.match(r"DRAF: (.+)", blk)
            if not m: continue
            n_checked += 1
            sent = m.group(1).strip(); sl = sent.lower()
            scores = [float(x) for x in re.findall(r"~([01]\.\d+)", blk)]
            top_s = max(scores) if scores else 0
            # baris akhir wajib dari rules (mis. "Day 4 on Rally") dipakai semua peserta: bukan kemiripan
            req_end = sent == last and end_re[0] is not None and end_re[0].search(sent)
            # URL yang diwajibkan rules (mis. post yang harus di-quote) juga bukan kemiripan
            req_url = re.fullmatch(r"https?://\S+", sent.strip()) and sent.strip().rstrip(".").lower() in rules_txt.lower()
            req_end = req_end or req_url
            exempt = any(t and t in sl for t in tagl) or (sent == last and any(a in sl for a in acts)) or bool(req_end)
            if top_s >= 0.6 and not exempt:
                who = (re.search(r"~[01]\.\d+ (@\w+): \"(.{0,80})", blk) or [None, "", ""])
                B(f"Kalimat mirip kutipan pesaing ({top_s:.2f}, {who[1]}): \"{sent[:80]}\" → tulis ulang dengan detail sendiri")
        if n_checked == 0:
            B("kemiripan.txt tidak berisi baris 'DRAF:' (jalankan kemiripan.js dengan draf terbaru)")
        else:
            drafted = {re.match(r"DRAF: (.+)", b).group(1).strip() for b in re.split(r"\n(?=DRAF: )", kt) if b.startswith("DRAF: ")}
            missing = [x for x in sentences(flat) if len(x.strip()) > 12 and x.strip() not in drafted]
            if missing: B("kemiripan.txt dibuat untuk versi draf lain (kalimat belum dicek: \"" + missing[0].strip()[:60] + "\"): jalankan ulang kemiripan.js")

# ---------- 7. Klaim personal dan butir wajib-jawab ----------
pi = 0
for s in sentences(flat):
    if re.search(r"\b(I|I've|I'd|I'm|my|me)\b", s) and re.search(r"\b(I've|I have|I had|I was|I lost|I held|I bought|I sold|I tried|I used|I made|I paid|I watched|I stopped|I started|I learned|I got|my (?:first|last|friend|cousin|wallet|bag)|\bI \w+ed\b)", s):
        pi += 1
        k = f"P{pi}"; a = answers.get(k, "")
        hyp = re.search(r"\b(imagine|suppose|say you|picture|if i)\b", s, re.I)
        al = a.lower()
        if not a: B(f"{k} klaim personal tanpa jawaban di answers.txt: \"{s.strip()[:90]}\" (tulis '{k} | pengguna: <detail dari pengguna>', '{k} | umum: <momen sehari-hari>', '{k} | publik: <kasus + sumber>' atau '{k} | hipotetis')")
        elif al.startswith("hipotetis") and not hyp: B(f"{k} ditandai hipotetis tapi kalimat tidak memakai penanda (Imagine/Suppose/If I)")
        elif al.startswith("umum"):
            # momen komposit hanya untuk hal kecil dan wajar: tanpa angka uang/persen, kerugian/keuntungan, aset, teman, pencapaian
            if re.search(r"[$€£¥]|\d+\s*(%|k\b|x\b|usd|eth|btc|sol|usdt|usdc)|\b(lost|made|earned|profit|gained|rekt|liquidated|my (friend|cousin|brother|sister|boss|wallet|bag|portfolio)|won|ranked|top \d+|hired|promoted)\b", s, re.I):
                B(f"{k} 'umum' tidak boleh untuk klaim spesifik (uang, angka, kerugian/keuntungan, aset, teman, pencapaian): \"{s.strip()[:90]}\" → pakai fakta 'pengguna:', ubah jadi hipotetis, atau kasus publik")
            elif len(al.split(":", 1)[-1].strip()) < 5: B(f"{k} 'umum:' wajib diisi momen yang dimaksud")
        elif al.startswith("publik"):
            if len(al.split(":", 1)[-1].strip()) < 8: B(f"{k} 'publik:' wajib diisi kasus dan sumbernya")
            MAN(f"{k} kasus publik ditulis sebagai kasus orang lain/berita, bukan pengalaman pengguna → kutip kalimat draf yang menandainya", kind="quote")
        elif not re.match(r"(pengguna|hipotetis|umum|publik)", al): B(f"{k} jawaban harus diawali 'pengguna:', 'umum:', 'publik:' atau 'hipotetis'")
# mission/style yang meminta pengalaman nyata: hipotetis tidak cukup untuk READY
LIVED_RE = r"seen (it )?yourself|something you have seen|you have (actually )?(seen|used|tried|played|been)|actually sat|your own experience|lived experience|tell us about (the|a) time|from experience|back it with|first.?hand"
if re.search(LIVED_RE, pref + "\n" + rules_txt, re.I):
    a = answers.get("LIVED", "")
    if not a.lower().startswith("pengguna"):
        B("LIVED: mission/style meminta pengalaman nyata. Tanyakan pengalaman pengguna dulu, lalu tulis 'LIVED | pengguna: <detail yang diberikan pengguna>' di answers.txt. Skenario hipotetis tidak cukup untuk READY")
# preferensi pengguna: label "AI" tidak dipakai di teks post, kecuali rules mewajibkannya
if re.search(r"\bAI\b", flat) and not any(re.search(r"\bAI\b", l) and not neg_re.search(l) and re.search(r"\b(must|mention|include|use)\b", l, re.I) for l in rule_lines):
    B("Kata \"AI\" muncul di draf (preferensi pengguna: jangan pakai label AI). Ganti dengan 'model', 'grader', 'validator' atau istilah resmi lain")
# status fitur: KB/brief menulis rencana (will/planned/coming), draf menulis sudah jalan (now/already/is live)
if re.search(r"\b(will be|planned|coming soon|coming to|is coming|not (yet )?live|not on mainnet)\b", brief_all) and re.search(r"\b(now (sends|scores|runs|uses|routes|lets)|already (sends|scores|runs|uses|live)|is (now )?live|went live)\b", flat, re.I):
    MAN("STATUS FITUR: brief/KB menyebut fitur masih rencana (will/planned/coming), draf menulis seolah sudah jalan → kutip kalimat draf yang sudah diganti ke bentuk rencana, atau 'n/a: <kutipan brief yang menyatakan sudah jalan>'", kind="na_ok", key="FITUR")
# aksi wajib yang tidak terlihat dari teks (cek situs/daftar klien): evaluator CC memberi 1 jika tidak ada bukti di teks
# (The Pit Crew, Des 2026: CC 1 "unverified"; peserta yang menulis "I checked, X is not a client" dapat CC 2)
if re.search(r"\b(check|verify|look up|confirm)\b[^.\n]{0,80}\b(website|site|\w+\.(xyz|com|io|org|app|fi|fun|net))\b", rules_txt, re.I):
    MAN("BUKTI AKSI: rules meminta aksi yang tidak terlihat dari teks (cek situs/daftar). Tulis satu kalimat singkat di draf bahwa sudah dicek (hanya jika memang sudah dicek, tanpa URL jika rules tidak memintanya) → kutip kalimatnya", key="BUKTI")
for label in ("USP", "PAIN"):
    MAN({"USP": "USP campaign (kutipan goal/KB) → kutip kalimat draf yang membawanya (atau 'n/a: <alasan>' untuk campaign tanpa produk)",
         "PAIN": "pain point audiens → kutip kalimat draf yang membawanya (atau 'n/a: <alasan>' untuk campaign tanpa produk)"}[label], kind="na_ok", key=label)
MAN("URUTAN: elemen yang posisinya TIDAK diatur rules tidak disusun persis mengikuti urutan daftar rules/brief (posisi yang diatur rules, misal lead with/end with, tetap dipatuhi) → kutip kalimat draf yang membuka bagian isi/mekanisme", key="URUTAN")
# preferensi pengguna: CTA jangan selalu "why" (variasikan bentuknya, lihat thinking.md E5 di skill)
last_sents = sentences(posts[-1]) if posts else []
if any(re.search(r"\bwhy\b", x, re.I) for x in last_sents[-2:]):
    info.append("CTA memakai 'why'. Pengguna tidak mau CTA selalu 'why': pastikan post sebelumnya tidak memakai bentuk yang sama, atau ganti dengan bentuk lain dari menu CTA")
for k in list(alias):
    if not answers.get(k) and answers.get(alias[k]): answers[k] = answers[alias[k]]
head2 = " ".join(sentences(flat)[:2]).lower()
for k, msg, early, kind in manual:
    a = answers.get(k, "")
    q = a.strip().strip('"“”')
    if not a:
        B(f"{k} belum dijawab: {msg}")
    elif kind == "source":
        if not re.match(r"(pengguna|brief|kb)\s*:", a.lower()): B(f"{k} jawaban harus diawali 'pengguna:', 'brief:' atau 'kb:' (sumber angka)")
    elif kind == "na_ok" and a.lower().startswith("n/a"):
        info.append(f"{k} dijawab n/a: {a[:100]}")
    elif q.lower() not in dl:
        B(f"{k} kutipan tidak ditemukan persis di draf: \"{q[:80]}\"")
    elif early and q.lower() not in head2:
        B(f"{k} kutipan harus ada di 2 kalimat pertama (rules 'lead with'): \"{q[:80]}\"")

# ---------- OUTPUT ----------
print("=" * 72); print("KONTRAK BRIEF"); print("=" * 72); print("\n".join(C))
print("\n" + "=" * 72); print("CEK RULES"); print("=" * 72)
for i, rl, st, res in R:
    print(f"[{st}] R{i}. {rl[:150]}")
    for s, t in res: print(f"      {s}: {t}")
print(f"\nPanjang: {nwords} kata | {ns} kalimat | {xlen(flat)} karakter X | post: {len(posts)}")
print(f"Kosakata brief di pembuka: {ratio:.0f}% | frasa 3 kata sama dengan brief (non-rules): {len(s_brief)}")
if ctx_only: print(f"Fakta hanya-KB: angka {kb_only_nums or 0} | istilah {kb_only_terms[:20] or 0}")
if sim_note: print(sim_note)
for x in info: print("INFO: " + x)
print("\nBUTIR WAJIB-JAWAB (tulis di answers.txt):")
for k, msg, _, _ in manual: print(f"  {k}{' (alias ' + alias[k] + ')' if k in alias else ''}: {msg}  → {'dijawab' if answers.get(k) else 'BELUM'}")
print("\n" + "=" * 72)
if block:
    print("READY-ALLOWED: NO")
    for b in block: print("  ✗ " + b)
    print("Perbaiki draf (bukan menjelaskan kenapa boleh dilewati), lalu jalankan gate lagi.")
else:
    print("READY-ALLOWED: YES")
    print("Masih wajib: evaluator buta per gate (prompts/evaluator.md) dan semua kutipan kelemahannya ditangani, lalu gate dijalankan ulang.")
sys.exit(1 if block else 0)
