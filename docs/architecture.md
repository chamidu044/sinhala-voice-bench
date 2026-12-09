# Architecture

The benchmark is two independent benches that write one shared results format, and a report step that turns results into a leaderboard.

```text
                 data/manifest.jsonl  +  audio (Hugging Face / local folder)
                                   |
                          svbench (command line)
                 +-----------------+------------------+
                 |                                    |
      Component benches (no agent)          End-to-end bench (WebRTC)
      ---------------------------           -------------------------
      stt_bench: stream clip -> STT         agent.py: LiveKit AgentSession
      tts_bench: text -> TTS -> judge STT        ^  audio both ways
                 |                          LiveKit room (local server)
                 |                               v
                 |                          caller.py: plays clips, records
                 |                          replies, times first audible sound
                 +-----------------+------------------+
                                   |
                     results/<date>/*.jsonl (raw rows)
                                   |
                     report.py: score + statistics
                                   |
               results/leaderboard.md / .csv  and  README table
```

## Design decisions

**1. Latency is measured by an outside caller, not by the agent.**
Frameworks report their own per-stage timings, but those miss audio buffering and network time. A 2026 study of Pipecat and LiveKit found their self-reported numbers were 9% to 22% below what a caller actually waited. So the caller bot records the audio it receives and times the first audible frame. LiveKit's own stage timings are still logged (`results/agent-metrics/`) to explain *where* the time went, but the headline number is always the caller's.

**2. The stopwatch is tested before it is trusted.**
`fake_agent.py` replies after a known delay. If the caller bot can't measure that within about 100 ms, real numbers aren't published.

**3. Raw outputs are stored; scores are computed later.**
Provider calls cost money and can't be repeated exactly. Storing transcripts and timestamps means we can fix a scoring bug and re-score every past run for free.

**4. Adding a provider is a config change.**
`registry.py` maps YAML to LiveKit plugin classes, so any service with a LiveKit plugin can be added without touching Python. This also keeps the benchmark close to how people really build agents.

**5. Two audio conditions.**
Every clip is tested clean (16 kHz) and through a simulated phone line (8 kHz, mu-law), because most commercial voice agents in Sri Lanka answer phone calls.

**6. One LLM held constant.**
In cascaded pipelines the LLM is fixed (Gemini Flash; Bedrock Nova for the all-AWS pipeline), so differences come from speech-to-text and text-to-speech.

**7. No turn detector model for Sinhala.**
LiveKit's turn detector supports 14 languages and Pipecat's Smart Turn 23; neither includes Sinhala (checked December 2026). Agents here use voice activity detection plus the STT's end-of-speech signal, which is what a Sinhala builder can use today. Measuring the cost of that gap is planned for v0.2.

## What is deliberately not here (yet)

- Pipecat versions of the pipelines (v1.0). The caller bot only needs audio in and out, so it will work unchanged.
- Telephony over real SIP trunks. The phone-line simulation covers audio quality but not carrier network delay.
- Any CXCaller code or customer data. The benchmark is fully independent.
