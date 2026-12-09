# Getting started

This guide takes you from an empty machine to a first leaderboard. Commands are shown for macOS/Linux; Windows differences are noted where they matter.

## 1. Install

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then, in the project folder:

```bash
uv sync --extra providers --extra dev
uv run pytest -q          # 30-odd tests, no keys needed, a few seconds
```

If the tests pass, the scoring code works on your machine.

Opening it in VS Code: **File, Open Folder**, pick `sinhala-voice-bench`. When VS Code asks for a Python interpreter, choose the one in `.venv`.

## 2. Add your keys

```bash
cp .env.example .env     # Windows: copy .env.example .env
```

Fill it in by following [api-keys.md](api-keys.md), then check:

```bash
uv run svbench check-env
```

## 3. Put some audio in place

The benchmark reads `data/manifest.jsonl` (the list of clips) and the audio folder set by `SVBENCH_DATA_DIR` (default `data/audio/`, which Git ignores).

While the real test set is being recorded, make a tiny one to try things out:

1. Record three or four lines from [`data/prompts/prompts.csv`](../data/prompts/prompts.csv) on your phone. WAV, M4A converted to WAV, or FLAC all work.
2. Save them as `data/audio/si/si-0001.wav` and so on.
3. Copy `data/manifest.example.jsonl` to `data/manifest.jsonl` and edit it so each line points at your files and has the exact words you said.

```bash
uv run svbench validate-data
```

## 4. Speech-to-text smoke test

```bash
uv run svbench stt --limit 5 --no-phone
uv run svbench report
```

- `--limit 5` takes at most 5 clips per lane.
- `--no-phone` skips the 8 kHz phone-line copy, which halves the time.
- `--service azure-stt` runs one service only.

Audio is streamed at real-time speed, so 5 clips of 5 seconds take about half a minute per service. The raw output goes to `results/<date>/stt-<run>.jsonl` and the tables to `results/leaderboard.md` and the README.

A failure on one service doesn't stop the run. It's recorded in the results file with the error message, which is exactly what you want to see in the week 1 smoke test.

## 5. TTS round trip

```bash
uv run svbench tts --limit 5 --judge azure
```

Each Sinhala sentence is spoken by every enabled TTS voice, and the audio is transcribed by the "judge" (Azure STT here) and scored. The audio files are saved under `results/<date>/tts-audio-*/` so you can listen to them.

## 6. End-to-end latency with a local LiveKit server

You need three terminals.

**Terminal 1: LiveKit server**

```bash
livekit-server --dev
```

**Terminal 2: first check the stopwatch with the fake agent**

```bash
# macOS / Linux
SVBENCH_FAKE_DELAY_MS=1000 uv run python -m svbench.e2e.fake_agent dev
# Windows PowerShell
$env:SVBENCH_FAKE_DELAY_MS="1000"; uv run python -m svbench.e2e.fake_agent dev
```

**Terminal 3: the caller bot**

```bash
uv run svbench e2e --pipeline configs/pipelines/fake-1000ms.yaml --limit 10
uv run svbench report
```

The fake agent replies 1.5 seconds after you stop talking (0.5 s to notice the silence plus the 1.0 s delay). The p50 for `fake-1000ms` should be close to 1500 ms. Whatever is above that is the harness's own overhead; it should be small (under about 100 ms) and steady. If it isn't, fix that before trusting any real numbers.

**Then a real pipeline:** stop the fake agent and start the real one in terminal 2:

```bash
SVBENCH_PIPELINE=configs/pipelines/p1-azure.yaml uv run python -m svbench.e2e.agent dev
```

and in terminal 3:

```bash
uv run svbench e2e --pipeline configs/pipelines/p1-azure.yaml --limit 10
uv run svbench e2e --pipeline configs/pipelines/p1-azure.yaml --limit 10 --phone   # phone-line audio
```

Add `--save-audio` to keep a recording of what the caller heard. It's very useful when a number looks strange.

## 7. Full run (week 4)

```bash
uv run svbench stt
uv run svbench tts
# for each pipeline: start its agent in terminal 2, then
uv run svbench e2e --pipeline configs/pipelines/<pipeline>.yaml
uv run svbench e2e --pipeline configs/pipelines/<pipeline>.yaml --phone
uv run svbench report
```

Before publishing, read [methodology.md](methodology.md#before-publishing-a-number) for the checklist.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `check-env` says MISSING but you filled it in | `.env` is not in the folder you run commands from |
| Google STT: permission denied | Service account lacks **Cloud Speech Client**, or the API is not enabled |
| AWS: `UnrecognizedClientException` | Wrong key or region; check `AWS_DEFAULT_REGION` |
| Amazon Transcribe rejects `si-LK` streaming | Region without Sinhala streaming; use `ap-south-1` |
| Caller bot: "no reply within timeout" | Agent worker not running, or running a different pipeline |
| Empty hypotheses from one service | Usually a wrong language code in its YAML; check the provider's docs |
