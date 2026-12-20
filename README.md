# rally-studio (Miftah)

Toolkit for Rally On Chain **text** campaigns (no video). Used by the skills `rally-onchain-studio` (create) and
`audit-rally` (audit). The skills are the authority on the workflow; this repo holds the scripts so they are never retyped.

| File | Runs in | What it does |
|---|---|---|
| `scripts/harvest.js` | browser, campaign page | Loads campaign + all submissions into `window.RALLY`, renders the brief (save it as `campaign.txt`) |
| `scripts/report.js` | browser, after harvest | Score stats, top 10, angle map, gate failures, own history, URLs of every submission, and POLA: every full-score post (all gates 2, EP 5, TQ 5) with each category's evaluator reason, plus every below-target post with the reason for each missed category (source for the skill's ATM pattern matrix, `pola.txt`) |
| `scripts/kemiripan.js` | browser, after harvest | Ranks all submissions vs the draft; matches each draft sentence to quoted competitor text (save as `kemiripan.txt`) |
| `scripts/teks-post.js` | browser, an X post page | Full text of one post from the page title (the /quotes page truncates). Save to `peserta.txt` |
| `scripts/poin.js` | browser, after harvest | Splits every submission's pts into quality vs engagement (gate multiplier M, Sorsa, Engagement Score, RQ part), board points (100 x pts^alpha), the writing ceiling, and what a target (`window.TARGET`) needs from engagement |
| `scripts/riwayat.js` | browser, any app page | Own submission history across campaigns |
| `scripts/gate.py` | sandbox | Builds the brief contract and runs every check. Prints `READY-ALLOWED: YES/NO`. **Only YES may be called READY.** |
| `prompts/evaluator.md` | Agent tool | Three blind evaluators fed exactly what Rally's evaluators see (CC without KB); max 2 fix rounds + 1 verification round |
| `prompts/rancangan.md` | before the first draft | Brief answers, material labels, trap map, reason layers + fit-check (opsi 1/opsi 2), structure, metaphor map, CTA form. Saved as `rancangan.txt` |

## Gate usage
```
python3 scripts/gate.py campaign.txt draft.txt --similar similar.txt --kemiripan kemiripan.txt --answers answers.txt [--mission N]
```
- `similar.txt`: first line `# dicek: <ISO time> | submissions: <n>`, then the real text of 3-8 nearest competitor posts split by `---`.
- `answers.txt`: one line per item the gate asks for, e.g. `M2 | <exact quote from the draft>`, `M5 | pengguna: streak 12 dari profil`, `P1 | pengguna: <detail the user gave>`.
  M numbers can shift when the draft changes; the fixed items also accept stable names: `USP |`, `PAIN |`, `URUTAN |`, `FITUR |`, `BUKTI |`.
- When rules ask for an action the text can't show (check a website or client list), the gate asks for one sentence in the draft saying it was checked (`BUKTI`); write it only if the check was really done.
- `kemiripan.txt`: rerun `kemiripan.js` after every sentence change and save its full output; never edit it by hand.
- A CTA ending in "why" prints an INFO line (the user wants varied CTA forms; not a blocker).
  Quotes are checked against the draft; a missing or invented quote keeps the gate at NO.

Tested 7 Dec 2026: OnePump "rewarded for staying" draft that scored CC 0 -> NO (KB-only facts, 132 words vs "two or three
sentences", brief vocabulary 49%); compliant draft -> YES; "Your Word of 2026" bad draft -> NO (em dash, starts with mention, streak not last).

Tested 11 Dec 2026 (`tests/job-before-crypto`): required end line "Day 5 on Rally" was wrongly flagged as copying competitors;
now exempt when it matches the rules' end pattern. Final draft -> YES, blind evaluators predicted all gates 2, EP 5, TQ 5.

Tested 20 Dec 2026 (`tests/pit-crew`, GenLayer x Conduit "The Pit Crew"): sofa-on-the-stairs idea, tag pump.fun.
Blind evaluators predicted all gates 2, EP 5, TQ 5 for `draft-posted.txt`. Real Rally score: CA 2, IA 2, **CC 1** (like and the
conduit.xyz check "unverified"), OA 2, **EP 4** (the pump.fun paragraph packed four ideas), TQ 5, RQ 4 -> 3.21 pts, rank 3/25.
The gate now returns NO on that draft (missing `BUKTI` sentence); `draft-fixed.txt` adds the check sentence and splits the paragraph.
`poin.js` on this campaign: writing ceiling 2.70; a 4.50 target needs Engagement Score ~0.86 at Sorsa x1.15, while the best ES in
the campaign was 0.55 (179 likes, 12.6k impressions). Only each account's best submission counts on the board.
