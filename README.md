# Sinhala Voice Bench

**How well do today's voice AI services understand and speak Sinhala?**
This project measures it in the open: speech-to-text accuracy, how fast a voice agent replies, and how understandable Sinhala text-to-speech is. We test three kinds of speech people in Sri Lanka actually use: Sinhala, Sri Lankan English, and the everyday mix of both ("මගේ order එක තාම deliver වෙලා නෑ").

> **Status:** early work in progress (v0.1 in development, target January 2027). The code runs; the test set is being recorded. Numbers will appear below once the first full run is done.

<!-- Chamidu: add one or two sentences here, in your own words, about why you started this. -->

---

## Why this exists

Voice agents are spreading fast: call centres, delivery updates, bank helplines. Almost every public benchmark for them is in English. For Sinhala there was no shared, open way to answer simple questions a builder has on day one:

- Which speech-to-text service gets Sinhala right most often?
- What happens when a caller mixes English words into a Sinhala sentence, as most of us do?
- How long does a caller wait for the agent to answer, measured the way a caller experiences it?
- Does the Sinhala voice actually sound understandable?

Google's FLEURS, the usual multilingual speech test set, has no Sinhala. The open-source turn detectors in LiveKit and Pipecat do not support Sinhala yet. This benchmark is a small step towards filling that gap, and everything in it (code, method, public test clips, raw results) is open so anyone can check it, rerun it or add to it.

## Leaderboard

<!-- LEADERBOARD:START -->
#### Speech-to-text: Sinhala

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v3 | 16k | 16.8 (11.2-22.6) | 7.5 (3.8-12.0) | 16.3-16.8 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 17.3 (12.8-22.0) | 3.9 (2.5-5.2) | 17.1-18.1 (3 runs) | - | 60 | 0 |
| azure-stt | 16k | 17.8 (12.1-24.4) | 5.9 (3.0-9.5) | 17.8-17.8 (3 runs) | 937 | 60 | 0 |
| aws-transcribe | 16k | 19.9 (14.5-26.2) | 4.7 (3.2-6.2) | 19.9-20.2 (3 runs) | 859 | 60 | 0 |
| google-chirp2 | 16k | 23.4 (16.4-30.1) | 8.7 (5.2-12.6) | 23.1-23.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 16.0 (10.9-21.7) | 6.8 (3.8-10.3) | 14.2-20.2 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 18.9 (12.7-25.9) | 6.2 (3.3-9.9) | 18.9-19.9 (3 runs) | 999 | 60 | 0 |
| aws-transcribe | 8k-phone | 19.9 (14.7-25.8) | 4.8 (3.3-6.4) | 19.9-20.7 (3 runs) | 837 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 25.7 (19.5-32.8) | 10.2 (5.4-16.1) | 24.9-25.7 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 29.9 (22.3-37.7) | 10.9 (7.3-14.9) | 29.4-30.2 (3 runs) | - | 60 | 0 |

#### Speech-to-text: Sri Lankan English

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 11.2 (6.9-16.2) | 5.7 (3.5-8.3) | 11.2-11.5 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 17.6 (11.6-23.6) | 12.1 (7.4-17.3) | 16.7-18.0 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 19.1 (14.2-24.5) | 12.9 (9.0-17.7) | 19.1-19.1 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 20.2 (15.0-25.8) | 14.0 (9.7-19.0) | 20.0-20.2 (3 runs) | 941 | 60 | 0 |
| azure-stt | 16k | 23.4 (17.6-29.8) | 15.5 (10.9-20.9) | 23.1-23.4 (3 runs) | 968 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 9.6 (6.4-13.6) | 4.5 (2.9-6.5) | 9.6-10.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 18.2 (12.0-24.3) | 12.4 (7.6-17.5) | 18.0-18.5 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 20.2 (15.2-25.6) | 13.8 (9.7-18.6) | 19.9-20.2 (3 runs) | 940 | 60 | 0 |
| google-chirp2 | 8k-phone | 20.2 (15.1-25.7) | 14.3 (10.0-19.3) | 20.2-20.5 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 23.7 (18.1-29.6) | 16.2 (11.5-21.5) | 22.9-23.7 (3 runs) | 1028 | 60 | 0 |

#### Speech-to-text: Code-mixed

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Mixed error % | Sinhala words % | English words % | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 38.8 (32.5-45.5) | 33.2 (26.8-39.6) | 22.6 | 24.0 | 17.9 | 37.6-39.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 43.4 (38.6-48.6) | 44.1 (39.0-49.8) | 19.6 | 14.0 | 26.5 | 42.0-44.1 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 49.0 (43.8-54.3) | 46.8 (42.5-51.1) | 24.5 | 16.6 | 31.5 | 49.0-49.0 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 50.8 (46.2-55.3) | 49.1 (45.2-53.1) | 25.4 | 19.2 | 32.1 | 50.8-50.8 (3 runs) | 883 | 60 | 0 |
| azure-stt | 16k | 60.7 (56.8-64.7) | 51.3 (47.4-55.5) | 36.7 | 35.1 | 35.8 | 60.7-60.7 (3 runs) | 942 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 33.3 (26.8-40.2) | 26.9 (20.9-33.3) | 21.5 | 22.5 | 17.9 | 30.9-33.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 45.3 (40.4-50.4) | 46.1 (41.3-51.0) | 20.6 | 15.5 | 25.9 | 42.7-45.3 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 50.6 (46.0-55.0) | 48.8 (45.0-52.9) | 25.2 | 18.8 | 32.1 | 50.3-50.6 (3 runs) | 870 | 60 | 0 |
| google-chirp2 | 8k-phone | 51.3 (45.8-56.8) | 47.9 (43.4-52.3) | 29.8 | 18.5 | 39.5 | 50.1-51.3 (3 runs) | - | 60 | 0 |
| azure-stt | 8k-phone | 61.4 (57.0-65.7) | 51.5 (47.5-55.6) | 38.8 | 36.5 | 39.5 | 61.4-62.4 (3 runs) | 1038 | 60 | 0 |

#### Text-to-speech intelligibility (round trip)

| Voice | Lane | Round-trip CER % (95% CI) | First audio p50 ms | Judge STT | Clips |
| --- | --- | --- | --- | --- | --- |
| azure-thilini | Sri Lankan English | 12.5 (5.1-22.2) | 132 | azure-stt | 20 |
| azure-sameera | Code-mixed | 52.4 (45.1-60.1) | 183 | azure-stt | 21 |
| azure-thilini | Code-mixed | 54.4 (46.5-62.5) | 182 | azure-stt | 21 |
| azure-thilini | Sinhala | 10.2 (5.7-16.1) | 178 | azure-stt | 23 |
| azure-sameera | Sinhala | 10.7 (6.3-16.8) | 192 | azure-stt | 23 |

_Lower is better everywhere. See docs/methodology.md for how each number is computed._
_A dash for final transcript time means a batch service: it answers after the whole clip is uploaded, so there is no live-streaming delay to measure._
<!-- LEADERBOARD:END -->

This section is generated by `svbench report` from the files in [`results/`](results/). Please don't edit it by hand.

## What we measure

| Measure | In plain words | Lower is better? |
| --- | --- | --- |
| Word error rate (WER) | Share of words the service got wrong | Yes |
| Character error rate (CER) | Same, letter by letter. Fairer for Sinhala, where spelling varies | Yes |
| Mixed error rate | WER for code-mixed speech that does not punish writing "order" as "ඕඩර්" | Yes |
| Response latency | Time from the caller's last word to the agent's first sound, measured by a separate caller bot | Yes |
| Round-trip CER for TTS | Read a Sinhala sentence aloud with TTS, transcribe it back, compare | Yes |

The full definitions, and the honest list of what these numbers can't tell you, are in [docs/methodology.md](docs/methodology.md).

## Services tested (v0.1)

Speech-to-text: Azure AI Speech, Amazon Transcribe, Google Cloud Chirp 2, ElevenLabs Scribe, plus optional OpenAI and self-hosted Whisper.
Text-to-speech: Azure Sinhala voices (Thilini, Sameera); Google and ElevenLabs once Sinhala support is confirmed.
Full voice agents: five pipelines built on [LiveKit Agents](https://github.com/livekit/agents), including one speech-to-speech model (Gemini Live). See [`configs/pipelines/`](configs/pipelines/).

Want a service added? It is usually a small YAML file, see [docs/adding-a-provider.md](docs/adding-a-provider.md).

## Quick start

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/) (a fast Python package manager).

```bash
# 1. Install
uv sync --extra providers --extra dev

# 2. Check that everything works (no API keys needed)
uv run pytest -q

# 3. Add your keys
cp .env.example .env          # Windows: copy .env.example .env
# fill in .env, following docs/api-keys.md
uv run svbench check-env

# 4. Smoke test: 5 clips per lane through every speech-to-text service
uv run svbench stt --limit 5 --no-phone
uv run svbench report
```

The full walkthrough, including the end-to-end latency test with a local LiveKit server, is in [docs/getting-started.md](docs/getting-started.md).

## New here? Start with these

1. [docs/walkthrough.md](docs/walkthrough.md): a 10-minute tour of the code, in the order it makes sense to read it.
2. [docs/architecture.md](docs/architecture.md): how the pieces fit together, and why they were built this way.
3. [docs/methodology.md](docs/methodology.md): exactly how every number is computed.

## Repository map

```text
configs/        one YAML per service and per pipeline (no keys in here)
data/           test set manifest, recording prompts, code-mixed spelling lexicon
docs/           everything you need to understand, run and extend the project
results/        raw results (JSON Lines) and the generated leaderboard
src/svbench/    the code
  metrics/      text normaliser, WER/CER/mixed error, latency, statistics
  e2e/          caller bot, agent under test, fake agent for checking the stopwatch
tests/          unit tests (no network, no keys)
```

## The test set

About 250 short clips across the three lanes, mostly recorded by volunteers with written consent, plus a selection from Google's openly licensed Sinhala corpus (OpenSLR 52). 30% of clips are kept private so nobody can tune a model on them. No customer call audio is ever used. Details: [docs/datacard.md](docs/datacard.md). If you'd like to lend your voice, see [docs/recording-guide.md](docs/recording-guide.md).

## Roadmap

- **v0.1 (Jan 2027):** speech-to-text accuracy, response latency, TTS round trip.
- **v0.2:** turn-taking: does the agent stop when you interrupt, and ignore "ow", "hari" and "ok"?
- **v1.0:** task success on scripted calls, a human listening panel for TTS, and the same pipelines on Pipecat.

## Contributing

Bug reports, new providers, better normalisation rules, more voices: all welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first; it's short.

## Licence

Code: [Apache 2.0](LICENSE). Audio and transcripts: see [DATA_LICENSE.md](DATA_LICENSE.md) (each clip carries its own licence).

## Acknowledgements

The outside-the-framework latency method follows the approach of [Latency, Speech Recognition and Turn-Taking in Voice Agents for Spanish Phone Negotiation](https://arxiv.org/pdf/2611.19118) (2026). Sinhala read speech from [OpenSLR 52](https://openslr.org/52/) (Kjartansson et al., SLTU 2018). Thank you to every volunteer who recorded clips.
