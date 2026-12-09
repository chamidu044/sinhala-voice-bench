# A 10-minute tour of the code

If you have just opened this repository for the first time, read the files in this order. Each step builds on the one before.

## 1. What a "clip" is: `src/svbench/dataset.py`

Everything starts with the manifest, `data/manifest.jsonl`: one line per audio clip, with the words actually spoken (the *reference*), the lane (`si`, `en` or `mixed`), who spoke it (an anonymous id), its licence, and whether it's public or hidden. `dataset.py` reads it and refuses bad lines loudly, because a silent mistake here would quietly corrupt every score.

## 2. How we score text: `src/svbench/metrics/`

- `normalize_si.py` cleans transcripts before comparing them: invisible zero-width joiners, two ways of storing the same Sinhala vowel, Sinhala digits, punctuation, upper and lower case. Read the docstring at the top. It's the most Sinhala-specific file in the project.
- `errors.py` lines up the reference and the transcript and counts substitutions, deletions and insertions. That gives WER (words) and CER (characters). It also has the **mixed error rate** for code-mixed speech, which uses `data/lexicon/code_mixed.tsv` so that "order" and "ඕඩර්" count as the same word.
- `stats.py` gives percentiles and bootstrap confidence intervals, so a 1-point difference between two services isn't oversold.
- `latency.py` finds when speech starts in an audio recording, from loudness. The caller bot uses it.

`tests/test_errors.py` checks our WER and CER against the `jiwer` library, so you can trust the alignment code even if you never read it.

## 3. How a service is created from YAML: `src/svbench/registry.py` and `configs/`

Open `configs/stt/azure.yaml`. It names the LiveKit plugin (`provider: azure`, `class: STT`) and the language code for each lane. `registry.build_service()` imports `livekit.plugins.azure` and calls `azure.STT(language="si-LK")`. API keys are never in YAML; each plugin reads its own environment variable from `.env`.

A pipeline (`configs/pipelines/p1-azure.yaml`) just names one STT, one LLM and one TTS, or one speech-to-speech model, plus the agent's instructions and greeting.

## 4. The three benches

- `stt_bench.py` streams each clip to each STT service at real-time speed and saves the transcript and timing.
- `tts_bench.py` has each voice read each sentence, transcribes it back with a fixed "judge" STT, and saves both.
- `e2e/` is the end-to-end test:
  - `agent.py` is a normal LiveKit voice agent built from a pipeline YAML.
  - `caller.py` is the caller bot. It joins the same room, plays clips, and times when replies become audible.
  - `fake_agent.py` replies with a beep after a known delay, to check the caller bot's stopwatch.

All three write raw rows through `results.py` into `results/<date>/*.jsonl`. Nothing is scored at this stage.

## 5. Turning raw rows into the leaderboard: `src/svbench/report.py`

`svbench report` reads every results file, keeps the latest run per service, scores it with the metrics above, and writes `results/leaderboard.md`, `results/leaderboard.csv` and the README table. Because scoring happens here, a fix to the normaliser can be applied to old runs without paying the providers again.

## 6. The command line: `src/svbench/cli.py`

Thin glue: it parses arguments and calls the pieces above. `svbench --help` lists everything.

---

### Where to make common changes

| I want to... | Edit |
| --- | --- |
| Add a speech-to-text or TTS service | a new YAML in `configs/stt/` or `configs/tts/` ([guide](adding-a-provider.md)) |
| Add a whole agent pipeline | a new YAML in `configs/pipelines/` |
| Accept another spelling of an English word in Sinhala script | `data/lexicon/code_mixed.tsv` |
| Change how text is cleaned before scoring | `metrics/normalize_si.py`, plus a test and a note in `methodology.md` |
| Change the leaderboard layout | `report.py` |
