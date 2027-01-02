---
title: Twitch-Channel-Points-Miner-v2.1 patch notes
scope: Twitch-Channel-Points-Miner-v2.1
tags:
- changelog
summary: Auto-generated commit log for Twitch-Channel-Points-Miner-v2.1 (deterministic).
related: []
web: []
---

### 2027-01-02
- `a9d3f19` chore(docs): refresh indexes + wiki

### 2027-01-01
- `8bb419f` chore(docs): refresh indexes + wiki

### 2026-12-31
- `a8eb57b` chore(docs): refresh indexes + wiki

### 2026-12-30
- `0569188` chore(docs): refresh indexes + wiki

### 2026-12-29
- `5300365` chore(docs): refresh indexes + wiki
- `b9a921d` fix(analytics): read a damaged journal without losing or doubling events

### 2026-12-29
- `f9014e0` fix(analytics): keep events added after a fold that left the journal behind
- `583436f` chore(docs): refresh indexes + wiki
- `d418bb9` perf(analytics): append points events instead of rewriting the history

### 2026-12-29
- `595c71b` chore(docs): refresh indexes + wiki

### 2026-12-28
- `dac5707` chore(docs): refresh indexes + wiki

### 2026-12-27
- `c542e35` chore(docs): refresh indexes + wiki

### 2026-12-26
- `6e78188` chore(docs): refresh indexes + wiki

### 2026-12-25
- `bd8d25b` chore(docs): refresh indexes + wiki

### 2026-12-24
- `5841e83` chore(docs): refresh indexes + wiki

### 2026-12-23
- `65ae15d` chore(docs): refresh indexes + wiki

### 2026-12-22
- `f47b68b` chore(docs): refresh indexes + wiki

### 2026-12-21
- `d4d44de` chore(docs): refresh indexes + wiki

### 2026-12-20
- `aee9816` chore(docs): refresh indexes + wiki

### 2026-12-19
- `6386535` chore(docs): refresh indexes + wiki

### 2026-12-18
- `9ce4d77` chore(docs): refresh indexes + wiki

### 2026-12-17
- `ca27fd3` chore(docs): refresh indexes + wiki

### 2026-12-16
- `2382ee0` chore(docs): refresh indexes + wiki

### 2026-12-15
- `85f8ba1` chore(docs): refresh indexes + wiki

### 2026-12-14
- `273ce95` chore(docs): refresh indexes + wiki

### 2026-12-13
- `122b4fc` chore(docs): refresh indexes + wiki

### 2026-12-12
- `c879f66` chore(docs): refresh indexes + wiki

### 2026-12-11
- `6942fc2` chore(docs): refresh indexes + wiki

### 2026-12-10
- `a9a08de` chore(docs): refresh indexes + wiki

### 2026-12-09
- `72dd00e` feat(drops): opt-in TCPM_DROP_LANE_ALL_CARRIERS to watch every channel on a reward track
- `41b3403` ci(docs-refresh): run on ubuntu-latest in this public fork
- `29e5733` fix(health): degrade /health during a sustained Twitch GQL outage
- `126d0f9` ci(tests): run pytest on ubuntu-latest
- `c9e0abb` chore(ci): docs-refresh workflow to DOCGEN_REF 26ecf96
- `4b350bd` chore(ci): add docs-refresh workflow (autowiki Phase 2) [skip ci] (#21)
- `61a390f` feat(drops): judge free-badge eligibility from the per-channel drop list
- `0bf87c6` feat(drops): find free-badge campaigns via streamdatabase games + per-channel drops
- `c24752a` feat(drops): free watch-time badges on not-followed channels (opt-in)
- `d1ac70d` fix(drops): give watch priority to one channel per reward track
- `8def63e` fix(watch): cap head-all rounds at 20 segments; gap counts from round end
- `4894fd7` feat(watch): head-all HLS mode and reward-choice watch priority
- `61ac2ce` fix(drops): give reward-choice channels a drops watch slot; refresh every 30 min
- `2562542` feat(watch): download real HLS segments for drop streams (opt-in)
- `d689644` fix(drops): name the real caller in reward-choice log lines
- `d5cb798` chore(compose): pass the reward-choice env vars to the miner
- `e0e4e94` fix(drops): judge a reward lane by its current stage (live data)
- `83b6db5` feat(drops): select the next unearned reward in reward-choice campaigns
- `09ff945` fix(deps): raise pillow and flask floors past known advisories
- `f4bfd12` fix(watch): log minute-watched timeouts at DEBUG
- `ee164d3` fix(login): do not crash on an empty persistent cookie
- `4654006` feat(chat): connect to Twitch IRC over TLS on port 6697
- `d839528` fix(drops): stop re-claiming drops that never stick
- `bf1f3ea` ci(dependabot): weekly thursday 03:30 Europe/Berlin slot, majors group, PR limit 2 for heavy builds (#25)
- `a0e7a07` ci: fleet-actions v2.1.8 (security-scan reports only when there is something to read, 3-day retention) (#24)
- `bad78cc` ci: fleet-actions security-scan + dependabot reaper stubs @v2.0.0 (#23)
- `1768be3` Pass ANALYTICS_TOKEN through compose, persist the GQL hash cache (#22)
- `c2539a7` Self-heal Twitch's rotating GraphQL persisted-query hashes (#20)
- `0795cef` chore(ci): group dependabot minor+patch updates [skip ci] (#19)
- `27b986c` Improvement sweep: fix runtime-add desync, add timeouts, guard API responses, gate dashboard, pin CI actions (#18)

<!--last:a9d3f196cdaf486d05d0f47cef23982c2969a191-->
