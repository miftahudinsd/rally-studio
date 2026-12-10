# rally-studio (Miftah)

Toolkit for Rally On Chain **text** campaigns (no video). Used by the skills `rally-onchain-studio` (create) and
`audit-rally` (audit). The skills are the authority on the workflow; this repo holds the scripts so they are never retyped.

| File | Runs in | What it does |
|---|---|---|
| `scripts/harvest.js` | browser, campaign page | Loads campaign + all submissions into `window.RALLY`, renders the brief (save it as `campaign.txt`) |
| `scripts/report.js` | browser, after harvest | Score stats, top 10, angle map, gate failures, own history |
| `scripts/kemiripan.js` | browser, after harvest | Ranks all submissions vs the draft; matches each draft sentence to quoted competitor text (save as `kemiripan.txt`) |
| `scripts/riwayat.js` | browser, any app page | Own submission history across campaigns |
| `scripts/gate.py` | sandbox | Builds the brief contract and runs every check. Prints `READY-ALLOWED: YES/NO`. **Only YES may be called READY.** |
| `prompts/evaluator.md` | Agent tool | Three blind evaluators fed exactly what Rally's evaluators see (CC without KB); max 2 fix rounds + 1 verification round |
| `prompts/rancangan.md` | before the first draft | Full facts in one ask, campaign trap map, specific-rule lesson test, logic check. Saved as `rancangan.txt` |

## Gate usage
```
python3 scripts/gate.py campaign.txt draft.txt --similar similar.txt --kemiripan kemiripan.txt --answers answers.txt [--mission N]
```
- `similar.txt`: first line `# dicek: <ISO time> | submissions: <n>`, then the real text of 3-8 nearest competitor posts split by `---`.
- `answers.txt`: one line per item the gate asks for, e.g. `M2 | <exact quote from the draft>`, `M5 | pengguna: streak 12 dari profil`, `P1 | pengguna: <detail the user gave>`.
  Quotes are checked against the draft; a missing or invented quote keeps the gate at NO.

Tested 7 Dec 2026: OnePump "rewarded for staying" draft that scored CC 0 -> NO (KB-only facts, 132 words vs "two or three
sentences", brief vocabulary 49%); compliant draft -> YES; "Your Word of 2026" bad draft -> NO (em dash, starts with mention, streak not last).

Tested 11 Dec 2026 (`tests/job-before-crypto`): required end line "Day 5 on Rally" was wrongly flagged as copying competitors;
now exempt when it matches the rules' end pattern. Final draft -> YES, blind evaluators predicted all gates 2, EP 5, TQ 5.
