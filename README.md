# Sinhala Voice Bench

**How well do today's voice AI services understand and speak Sinhala?**
This project measures it in the open: speech-to-text accuracy, how fast a voice agent replies, and how understandable Sinhala text-to-speech is. We test three kinds of speech people in Sri Lanka actually use: Sinhala, Sri Lankan English, and the everyday mix of both ("මගේ order එක තාම deliver වෙලා නෑ").

> **Status:** early results (December 2026). The first full run is done: 180 clips from 3 volunteer speakers, who each read the same 60 lines. That's a small test set, so please read the notes above the leaderboard before quoting a number. More speakers are planned for v0.1 (target January 2027).

---

## Why this exists

Voice agents are spreading fast: call centres, delivery updates, bank helplines. Almost every public benchmark for them is in English. For Sinhala there was no shared, open way to answer simple questions a builder has on day one:

- Which speech-to-text service gets Sinhala right most often?
- What happens when a caller mixes English words into a Sinhala sentence, as most of us do?
- How long does a caller wait for the agent to answer, measured the way a caller experiences it?
- Does the Sinhala voice actually sound understandable?

Google's FLEURS, the usual multilingual speech test set, has no Sinhala. The open-source turn detectors in LiveKit and Pipecat do not support Sinhala yet. This benchmark is a small step towards filling that gap, The code, the method, the test script and the raw results are all open, so anyone can check them, rerun them or add to them. The recordings aren't published yet: we'll release the public share of the audio once every speaker has signed the consent form.

## Leaderboard

A few things to know before reading these tables:

- **These are early results from a small test set.** There are 3 speakers, and each one read the same 60 lines (20 per lane). One speaker is much harder for every service in Sinhala, so the Sinhala averages move a lot with that one person.
- **The order isn't a ranking.** Rows are sorted by error rate, but when two services' 95% ranges overlap, treat them as tied. In Sinhala there's no clear winner yet.
- **Numbers count the same written as digits or as words** ("four five two one" = "4521"), and so does a word written as one piece or two. These scoring rules were added after we saw the first results. The same data scored the original way is in [`results/leaderboard-rules1.md`](results/leaderboard-rules1.md), and [docs/methodology.md](docs/methodology.md) explains both.
- **Text-to-speech scores depend on the judge.** A speech-to-text service (named in the "Judge STT" column) transcribes each voice, so its own mistakes are mixed in. Only compare voices that had the same judge.
- **Text-to-speech latency isn't measured reliably yet.** The "First audio" numbers changed a lot between runs with the same voices, so please don't quote them.

<!-- LEADERBOARD:START -->
#### Speech-to-text: Sinhala

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| azure-stt | 16k | 8.8 (5.3-12.6) | 3.5 (2.0-5.3) | 8.8-8.8 (3 runs) | 937 | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 11.5 (7.3-15.6) | 4.4 (2.8-6.0) | 10.9-11.7 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 11.7 (6.8-17.5) | 7.1 (3.6-11.5) | 11.7-12.0 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 13.6 (8.4-19.0) | 4.9 (2.8-7.2) | 13.3-13.6 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 14.9 (9.7-20.4) | 5.7 (3.7-7.8) | 14.9-14.9 (3 runs) | 859 | 60 | 0 |
| azure-stt | 8k-phone | 9.1 (5.4-13.0) | 3.9 (2.3-5.7) | 9.1-9.1 (3 runs) | 999 | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 12.5 (7.8-17.7) | 6.9 (4.0-10.5) | 11.7-14.4 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 13.9 (8.8-19.1) | 5.8 (3.8-8.1) | 13.9-14.1 (3 runs) | 837 | 60 | 0 |
| google-chirp2 | 8k-phone | 17.1 (11.0-23.8) | 7.1 (4.3-10.1) | 17.1-17.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 17.9 (11.2-25.1) | 10.9 (5.8-17.0) | 17.9-18.1 (3 runs) | - | 60 | 0 |

#### Speech-to-text: Sri Lankan English

| Service | Audio | WER % (95% CI) | CER % (95% CI) | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v3 | 16k | 7.3 (3.9-11.0) | 2.4 (1.4-3.5) | 6.1-7.4 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 8.3 (5.8-11.2) | 3.9 (2.6-5.4) | 8.3-8.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v2 | 16k | 8.4 (5.4-11.8) | 3.3 (2.1-4.7) | 8.4-8.7 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 9.7 (7.1-12.8) | 4.2 (3.0-5.6) | 9.6-9.7 (3 runs) | 941 | 60 | 0 |
| azure-stt | 16k | 13.4 (9.9-17.3) | 6.0 (4.3-7.9) | 13.0-13.4 (3 runs) | 968 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 7.8 (5.3-11.0) | 2.8 (2.0-3.9) | 7.8-8.4 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 7.8 (4.4-11.7) | 2.7 (1.7-3.9) | 7.4-8.3 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 9.6 (6.9-12.7) | 5.1 (3.5-6.8) | 9.6-9.9 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 9.9 (7.2-12.9) | 4.5 (3.4-5.8) | 9.7-9.9 (3 runs) | 940 | 60 | 0 |
| azure-stt | 8k-phone | 13.7 (10.3-17.5) | 6.6 (4.9-8.4) | 12.7-13.7 (3 runs) | 1028 | 60 | 0 |

#### Speech-to-text: Code-mixed

| Service | Audio | WER % (95% CI) | CER % (95% CI) | Mixed error % | Sinhala words % | English words % | WER % across repeats | Final transcript p50 (ms) | Clips | Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| elevenlabs-scribe-v2 | 16k | 38.8 (32.5-45.5) | 33.3 (27.0-39.7) | 22.6 | 24.3 | 17.9 | 37.6-39.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 16k | 42.3 (37.2-47.6) | 44.4 (39.3-50.1) | 18.5 | 13.1 | 24.7 | 41.3-43.4 (3 runs) | - | 60 | 0 |
| google-chirp2 | 16k | 47.6 (42.9-52.6) | 47.1 (42.8-51.3) | 23.1 | 15.3 | 31.5 | 47.6-47.6 (3 runs) | - | 60 | 0 |
| aws-transcribe | 16k | 50.8 (46.2-55.3) | 49.3 (45.5-53.4) | 25.4 | 19.4 | 32.1 | 50.8-50.8 (3 runs) | 883 | 60 | 0 |
| azure-stt | 16k | 58.9 (54.4-63.5) | 51.6 (47.7-55.7) | 34.9 | 32.8 | 35.8 | 58.9-58.9 (3 runs) | 942 | 60 | 0 |
| elevenlabs-scribe-v2 | 8k-phone | 33.3 (26.8-40.2) | 27.1 (21.0-33.3) | 21.5 | 22.8 | 17.9 | 30.9-33.3 (3 runs) | - | 60 | 0 |
| elevenlabs-scribe-v3 | 8k-phone | 45.3 (40.4-50.4) | 46.3 (41.5-51.2) | 20.6 | 15.7 | 25.9 | 42.0-45.3 (3 runs) | - | 60 | 0 |
| google-chirp2 | 8k-phone | 49.2 (43.9-54.6) | 48.1 (43.7-52.6) | 27.7 | 16.8 | 39.5 | 49.0-49.2 (3 runs) | - | 60 | 0 |
| aws-transcribe | 8k-phone | 50.6 (46.0-55.0) | 49.1 (45.3-53.1) | 25.2 | 19.0 | 32.1 | 50.3-50.6 (3 runs) | 870 | 60 | 0 |
| azure-stt | 8k-phone | 60.0 (55.2-64.8) | 51.7 (47.7-55.8) | 37.4 | 34.7 | 39.5 | 60.0-61.0 (3 runs) | 1038 | 60 | 0 |

#### Text-to-speech intelligibility (round trip)

| Voice | Lane | Round-trip CER % (95% CI) | First audio p50 ms | Judge STT | Clips |
| --- | --- | --- | --- | --- | --- |
| azure-thilini | Sri Lankan English | 1.1 (0.2-2.3) | 526 | elevenlabs-scribe-v2 | 20 |
| azure-sameera | Code-mixed | 32.6 (22.4-43.3) | 523 | elevenlabs-scribe-v2 | 21 |
| azure-thilini | Code-mixed | 35.2 (25.1-46.0) | 530 | elevenlabs-scribe-v2 | 21 |
| azure-thilini | Sinhala | 18.0 (11.4-27.7) | 525 | elevenlabs-scribe-v2 | 23 |
| azure-sameera | Sinhala | 21.0 (13.5-30.1) | 558 | elevenlabs-scribe-v2 | 23 |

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

Right now: 180 short clips across the three lanes, recorded by 3 volunteers who each read the same 60-line script. The plan for v0.1 is more speakers, and possibly some clips from Google's openly licensed Sinhala corpus (OpenSLR 52). The script itself is public (`data/prompts/prompts.csv`), but the audio for about 30% of clips is never published. That way, a service can't have been trained on those exact recordings. No customer call audio is ever used. Details: [docs/datacard.md](docs/datacard.md). If you'd like to lend your voice, see [docs/recording-guide.md](docs/recording-guide.md).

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
