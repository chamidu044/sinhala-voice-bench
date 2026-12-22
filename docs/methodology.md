# Methodology

This page defines every number on the leaderboard. If you think a rule is unfair to a service, please open an issue. That is how a benchmark gets better.

## Lanes

| Lane | What it contains | Reference transcript rule |
| --- | --- | --- |
| `si` | Sinhala speech, read and conversational | Sinhala script |
| `en` | English spoken by Sri Lankans | Standard English spelling |
| `mixed` | Sinhala sentences with English words in them | Sinhala words in Sinhala script, English words in Latin script |

## Text normalisation (before any scoring)

Applied identically to references and transcripts (`src/svbench/metrics/normalize_si.py`):

1. Unicode NFC, so two-part Sinhala vowel signs stored in different ways become identical.
2. Remove zero-width characters (ZWJ, ZWNJ, zero-width space, word joiner, BOM). ZWJ changes how some Sinhala conjuncts are drawn, but services disagree on it and readers don't care.
3. Sinhala Lith digits (෦ to ෯) become 0 to 9.
4. Remove apostrophes; turn all other punctuation and symbols into spaces.
5. Lowercase (affects Latin letters only).
6. Collapse whitespace.

**Not normalised, on purpose:** numbers written as words versus digits ("දහය" versus "10"), and spelling variants of Sinhala words. Both count as errors in v0.1. CER softens spelling differences. Number handling is a known limitation, listed below.

## Speech-to-text metrics

- **WER** = (substitutions + deletions + insertions) / reference words, summed over all clips in a lane (corpus-level, not an average of per-clip rates).
- **CER** = the same over Unicode code points, spaces included. A Sinhala vowel sign counts as one character.
- **Mixed error rate** (code-mixed lane only) = WER after both texts pass through the spelling lexicon `data/lexicon/code_mixed.tsv`, which maps Sinhala-script spellings of English words ("ඕඩර්") to the Latin spelling used in references ("order"). We also report errors on Sinhala words and on English words separately, charged to the script of the reference word.
- **Final transcript time (p50)**: in streaming mode, time from the end of the audio we sent to the last final transcript. It includes one second of trailing silence handling, so compare services with each other, not with other benchmarks.
- **Spelling variants**: a few Sinhala words have two accepted spellings, one closer to speech and one to formal writing (වෙලාව / වේලාව, ඕනෙ / ඕනේ). These are folded into one spelling before scoring, so no service is marked wrong for choosing either. The full list is `SPELLING_VARIANTS` in `src/svbench/metrics/normalize_si.py`; it only grows when a native reader agrees two forms are the same word.
- **95% CI**: percentile bootstrap over clips (2,000 resamples, fixed seed). If two services' intervals overlap a lot, treat them as tied.
- **Repeats**: the same audio does not always get the same transcript; we saw one service switch between "order" and "ඕර්ඩර්" on the same clip. Published runs use `svbench stt --repeats 3`. The headline WER and its CI come from the first pass only (sending a clip again doesn't make it a new clip), and the "WER % across repeats" column shows the lowest and highest WER over all passes.

Streaming services get audio in 20 ms frames at real-time speed, then one second of silence. Batch-only services (marked `mode: batch`) get the whole clip at once and are not given a final transcript time.

## End-to-end latency

- **Response latency** = first audible frame of the agent's reply minus the end of the caller's words, both on the caller bot's clock.
  - "End of words" is found in the clip itself: the last 10 ms frame louder than (clip peak minus 30 dB). Trailing silence in a recording is not counted.
  - "Audible" = louder than -45 dBFS for at least 60 ms.
- Reported as p50 (with bootstrap CI) and p95 over all turns, for clean and phone-line audio separately.
- **Greeting latency** = first audible frame after the caller joins.
- Calls are restarted every 8 turns so the conversation history doesn't grow.
- Agents run against a local LiveKit server on the same machine as the caller bot. This removes internet delay between caller and agent, so the numbers reflect the services, not your home connection. Delay to each provider's API is included, because a real agent pays it too.
- The harness is validated with `fake_agent.py`; the measured overhead is reported alongside the results.

## TTS round trip

Each sentence is synthesised by the TTS voice, resampled to 16 kHz, and transcribed in batch mode by a fixed judge STT (Azure by default, stated in the table). **Round-trip CER** is the CER between the original sentence and the judge's transcript. It mixes TTS and judge errors, so it's only meaningful for comparing voices with the same judge. **First audio p50** is time from request to first audio chunk.

## Hidden split

About 30% of clips are never published. Scores include them. If a service suddenly does much better on public clips than hidden ones, that's a sign of tuning on the public set.

## Known limitations

- About 250 clips is small. Treat differences inside the confidence intervals as ties.
- Volunteer speakers are not a representative sample of Sri Lanka (age, region, accent).
- Number words versus digits are not normalised.
- Round-trip CER is not naturalness. A human listening panel is planned for v1.0.
- Provider models change without notice. Every result row records the date and versions; results are a snapshot.

## Before publishing a number

- [ ] The fake agent check passed in the same session (overhead small and steady).
- [ ] Every service with more than 10% failed clips is investigated, not just reported.
- [ ] Surprising winners and losers are listened to by a person (`--save-audio`).
- [ ] Prices are filled in from the pricing pages on the run date.
- [ ] Model names and regions are recorded in the write-up.
