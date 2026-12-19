# rally-studio (Miftah)

Toolkit for Rally On Chain **text** campaigns (no video). Used by the skills `rally-onchain-studio` (create) and
`audit-rally` (audit). The skills are the authority on the workflow; this repo holds the scripts so they are never retyped.

| File | Runs in | What it does |
|---|---|---|
| `scripts/harvest.js` | browser, campaign page | Loads campaign + all submissions into `window.RALLY`, renders the brief (save it as `campaign.txt`) |
| `scripts/report.js` | browser, after harvest | Score stats, top 10, angle map, gate failures, own history, URLs of every submission |
| `scripts/kemiripan.js` | browser, after harvest | Ranks all submissions vs the draft; matches each draft sentence to quoted competitor text (save as `kemiripan.txt`) |
| `scripts/teks-post.js` | browser, an X post page | Full text of one post from the page title (the /quotes page truncates). Save to `peserta.txt` |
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
  M numbers can shift when the draft changes; the fixed items also accept stable names: `USP |`, `PAIN |`, `URUTAN |`, `FITUR |`.
- `kemiripan.txt`: rerun `kemiripan.js` after every sentence change and save its full output; never edit it by hand.
- A CTA ending in "why" prints an INFO line (the user wants varied CTA forms; not a blocker).
  Quotes are checked against the draft; a missing or invented quote keeps the gate at NO.

Tested 7 Dec 2026: OnePump "rewarded for staying" draft that scored CC 0 -> NO (KB-only facts, 132 words vs "two or three
sentences", brief vocabulary 49%); compliant draft -> YES; "Your Word of 2026" bad draft -> NO (em dash, starts with mention, streak not last).

Tested 11 Dec 2026 (`tests/job-before-crypto`): required end line "Day 5 on Rally" was wrongly flagged as copying competitors;
now exempt when it matches the rules' end pattern. Final draft -> YES, blind evaluators predicted all gates 2, EP 5, TQ 5.

Tested 20 Dec 2026 (`tests/pit-crew`, GenLayer x Conduit "The Pit Crew"): sofa-on-the-stairs idea, tag @pumpdotfun.
`draft-ep4.txt` (one hypothetical reason for the tag, CTA dichotomy not set up by the body) -> blind evaluators EP 4.
`draft.txt` (reason stack: pitch + launches lost to transactions that never land + "a chain they don't control today";
metaphor fully mapped; CTA reuses the body's image, no "why") -> gate YES, evaluators all gates 2, EP 5, TQ 5.
The bridge "that is the bit of the @A and @B story" shared 3-word phrases with the #1 post and was caught by the gate.
