(async () => {
  const HANDLE = 'miftahudinsd9';
  const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const addr = location.pathname.split('/campaigns/')[1].split(/[/?#]/)[0];
  const d = await fetch('/api/campaigns/' + addr).then(r => r.json());
  let subs = [];
  for (let off = 0; off < 3000; off += 100) {
    const r = await fetch(`/api/submissions?campaignAddress=${addr}&orderByPoints=true&includeZeroPoints=true&includeDisqualified=true&limit=100&offset=${off}`);
    if (!r.ok) break;
    const j = await r.json();
    const arr = Array.isArray(j) ? j : (j.submissions || []);
    subs = subs.concat(arr);
    if (arr.length < 100) break;
  }
  const sc = x => Number(x.atto_score) / 1e18;
  window.RALLY = {
    me: HANDLE, addr, campaign: d,
    subs: subs.map(s => ({
      u: s.xUsername, tweet: s.tweetId, mission: s.missionId, ts: s.timestamp,
      raw: s.attoRawScore / 1e18, at: Number(s.atemporalPoints) / 1e18, tp: Number(s.temporalPoints) / 1e18, dq: !!s.disqualifiedAt,
      an: Object.fromEntries((s.analysis || []).map(x => [x.category, { s: sc(x), m: Number(x.atto_max_score) / 1e18, a: x.analysis }]))
    })),
    done: true
  };
  const W = ['EP', 'TQ', 'RT', 'LK', 'RP', 'QR', 'FR', 'IM'];
  const mw = (d.metricWeights || []).map((w, i) => (W[i] || 'M' + i) + ' ' + w).join(', ');
  const gw = ['Alignment', 'Accuracy', 'Compliance', 'Originality'].map((g, i) => g + ' ' + (d.gateWeights || [])[i]).join(', ');
  const missions = (d.missions || []).map(m =>
    '## MISSION: ' + m.title + '\nid ' + m.id + ' | type ' + m.type + ' | evaluateTweetText ' + m.evaluateTweetText + ' | format ' + m.format + ' | active ' + m.active +
    (m.sourceVideoUrl ? '\nsourceVideo ' + m.sourceVideoUrl : '') + (m.videoRules ? '\nVIDEO RULES\n' + m.videoRules : '') +
    '\n\nDESCRIPTION\n' + m.description + '\n\nRULES\n' + m.rules).join('\n\n');
  const txt = '# ' + d.title + '\naddress ' + addr + ' | creator @' + d.xUsername + ' | ' + (d.startDate || '').slice(0, 10) + ' s/d ' + (d.endDate || '').slice(0, 10) +
    ' | period ' + d.periodLengthDays + ' hari x ' + d.campaignDurationPeriods + ' | maxWinners ' + d.maxWinners + ' | alpha ' + d.alpha +
    '\nminFollowers ' + d.minimumFollowers + ' | minSorsa ' + d.minimumSorsaScore + ' | onlyVerified ' + d.onlyVerifiedUsers + ' | maxSubs/user ' + d.maxSubmissionsPerParticipant + ' | allowOldTweets ' + d.allowOldTweets +
    '\nGATE WEIGHTS: ' + gw + '\nMETRIC WEIGHTS: ' + mw +
    '\nSubmissions terbaca: ' + subs.length +
    '\n\nGOAL\n' + d.goal + '\n\nSTYLE\n' + d.style + '\n\nCAMPAIGN RULES\n' + d.rules + '\n\nTARGET AUDIENCE\n' + d.targetAudience +
    '\n\n' + missions + '\n\n# KNOWLEDGE BASE\n' + d.knowledgeBase;
  document.body.innerHTML = '<article><pre style="white-space:pre-wrap">' + esc(txt) + '</pre></article>';
})();
'harvest started'
