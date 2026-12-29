---
title: Twitch-Channel-Points-Miner-v2.1 code map
scope: Twitch-Channel-Points-Miner-v2.1
tags:
- code-map
- mermaid
- structure
- auto
summary: 'Code map: Twitch-Channel-Points-Miner-v2.1 — 41 components, 40 call-dependencies
  (top); core: FakeResponse, utils.py, ScriptedClient, RateLimiter.py'
related: []
web: []
---

Code map: Twitch-Channel-Points-Miner-v2.1 — 41 components, 40 call-dependencies (top); core: FakeResponse, utils.py, ScriptedClient, RateLimiter.py

_Auto-generated (deterministic, no AI) from the symbol index._

## Core components (PageRank — most depended-upon)
- `FakeResponse` — 0.039
- `utils.py` — 0.035
- `ScriptedClient` — 0.024
- `RateLimiter.py` — 0.022
- `GQLHealer.py` — 0.022
- `Bet.py` — 0.020
- `gql_check.py` — 0.020
- `Stream.py` — 0.017
- `constants.py` — 0.016
- `Exceptions.py` — 0.015
- `Streamer.py` — 0.015
- `logger.py` — 0.015

## Call dependencies (who calls whom)
```mermaid
graph LR
  n_AnalyticsServer["AnalyticsServer"]
  n_AnalyticsServer_py["AnalyticsServer.py"]
  n_AnalyticsStore_py["AnalyticsStore.py"]
  n_Bet["Bet"]
  n_Bet_py["Bet.py"]
  n_Campaign["Campaign"]
  n_Chat_py["Chat.py"]
  n_ClientIRC["ClientIRC"]
  n_CountingOps["CountingOps"]
  n_Discord["Discord"]
  n_DropLaneSwitcher["DropLaneSwitcher"]
  n_DropLanes_py["DropLanes.py"]
  n_DropSchedule_py["DropSchedule.py"]
  n_FakeResponse["FakeResponse"]
  n_FreeBadgePlanner["FreeBadgePlanner"]
  n_FreeBadges_py["FreeBadges.py"]
  n_GQLHealer["GQLHealer"]
  n_GQLHealer_py["GQLHealer.py"]
  n_HLSFetcher["HLSFetcher"]
  n_HLSFetcher_py["HLSFetcher.py"]
  n_PubsubTopic_py["PubsubTopic.py"]
  n_RateLimiter["RateLimiter"]
  n_SimClock["SimClock"]
  n_Stream["Stream"]
  n_Streamer["Streamer"]
  n_Streamer_py["Streamer.py"]
  n_Telemetry["Telemetry"]
  n_Telemetry_py["Telemetry.py"]
  n_Twitch["Twitch"]
  n_TwitchChannelPointsMiner["TwitchChannelPointsMiner"]
  n_TwitchLogin["TwitchLogin"]
  n_TwitchWebSocket["TwitchWebSocket"]
  n_WebSocketsPool["WebSocketsPool"]
  n_example_py["example.py"]
  n_gql_check_py["gql_check.py"]
  n_main_py["main.py"]
  n_runpy_converter_py["runpy_converter.py"]
  n_script_js["script.js"]
  n_settings_loader_py["settings_loader.py"]
  n_test_analytics_store_py["test_analytics_store.py"]
  n_utils_py["utils.py"]
  n_AnalyticsServer -->|58| n_AnalyticsServer_py
  n_AnalyticsServer -->|31| n_Telemetry
  n_Discord -->|28| n_RateLimiter
  n_FreeBadgePlanner -->|26| n_FreeBadges_py
  n_AnalyticsServer -->|15| n_AnalyticsStore_py
  n_DropLaneSwitcher -->|15| n_DropLanes_py
  n_TwitchChannelPointsMiner -->|14| n_Twitch
  n_WebSocketsPool -->|14| n_Streamer
  n_TwitchChannelPointsMiner -->|13| n_WebSocketsPool
  n_TwitchChannelPointsMiner -->|12| n_utils_py
  n_TwitchChannelPointsMiner -->|12| n_PubsubTopic_py
  n_AnalyticsServer -->|12| n_Telemetry_py
  n_example_py -->|11| n_Streamer_py
  n_AnalyticsServer -->|11| n_Discord
  n_example_py -->|10| n_Bet_py
  n_TwitchChannelPointsMiner -->|9| n_AnalyticsStore_py
  n_Twitch -->|9| n_TwitchLogin
  n_Telemetry -->|9| n_FakeResponse
  n_Twitch -->|8| n_Stream
  n_AnalyticsServer -->|7| n_RateLimiter
  n_Twitch -->|7| n_Streamer
  n_GQLHealer -->|7| n_GQLHealer_py
  n_HLSFetcher -->|7| n_HLSFetcher_py
  n_TwitchChannelPointsMiner -->|6| n_SimClock
  n_runpy_converter_py -->|6| n_TwitchChannelPointsMiner
  n_Twitch -->|6| n_utils_py
  n_Twitch -->|6| n_DropSchedule_py
  n_WebSocketsPool -->|5| n_Twitch
  n_FreeBadgePlanner -->|5| n_CountingOps
  n_Twitch -->|5| n_GQLHealer
  n_WebSocketsPool -->|5| n_TwitchWebSocket
  n_Bet -->|5| n_Bet_py
  n_AnalyticsServer -->|4| n_gql_check_py
  n_ClientIRC -->|4| n_Chat_py
  n_script_js -->|4| n_test_analytics_store_py
  n_Twitch -->|4| n_Bet
  n_Twitch -->|4| n_Campaign
  n_main_py -->|4| n_settings_loader_py
  n_TwitchChannelPointsMiner --> n_Streamer_py
  n_HLSFetcher --> n_SimClock
```

## Largest components (by member count)
- `Twitch` — 45 members
- `Telemetry` — 28 members
- `Bet` — 24 members
- `Streamer` — 21 members
- `Discord` — 18 members
- `GQLHealer` — 17 members
- `FreeBadgePlanner` — 16 members
- `HLSFetcher` — 16 members
- `WebSocketsPool` — 13 members
- `Stream` — 13 members
- `TwitchLogin` — 12 members
- `TwitchChannelPointsMiner` — 10 members
- `GlobalFormatter` — 9 members
- `ClientIRC` — 8 members
- `EventPrediction` — 7 members
