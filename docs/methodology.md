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

Spelling variants of Sinhala words are handled by a short list, described under the metrics below.

### Scoring rules v2: numbers and split words

**These two rules were added on 22 December 2026, after we had seen the first full results.** We added them because reading the transcripts showed that much of the gap between services came from how they *write* things, not from what they *heard*. Because the rules came after the results, we publish both versions: `results/leaderboard.md` uses v2, and `results/leaderboard-rules1.md` is the same data scored the original way (`svbench report --rules 1`). Both rules apply to every service and every lane, to the reference and the transcript alike (`src/svbench/metrics/numbers.py`).

1. **A number counts the same as digits or as words.** "එක දෙක තුන හතර පහ හය" and "123456" match, and so do "four five two one", "4 5 2 1", "452 1" and "4521". The same goes for "forty two" and "42", "twenty third" and "23rd", "දහයට" and "10 ට", and "පන්දහසක්" and "5000". "10:00" counts as "10", "5,000" as "5000", and "07" as "7". Digits next to each other are joined, so **a whole number counts as one word**. Getting one digit of a 9-digit ID wrong is one error, not nine, and the number lines now have fewer reference words than before. The Sinhala word "එක" only counts as the number 1 when it's next to another number word. On its own it usually means "the" ("order එක"), and writing "1" there is still an error.
2. **A word written as one piece or as two still matches.** "කාඩ් පත" matches "කාඩ්පත", and "නැතිවුණා" matches "නැති වුණා". We only join or split when the result exactly rebuilds a word, or a pair of neighbouring words, in that clip's reference. Sinhala spacing varies between writers, and services differ the same way.

Under v1 these differences counted as full errors. The v1 numbers are still useful for showing how a service formats its output.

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

Each sentence is synthesised by the TTS voice, resampled to 16 kHz, and transcribed in batch mode by a fixed judge STT (Azure by default, stated in the table). **Round-trip CER** is the CER between the original sentence and the judge's transcript. It mixes TTS and judge errors, so it's only meaningful for comparing voices with the same judge. **First audio p50** is time from request to first audio chunk. It isn't reliable yet: with the same Azure voices it was about 130 to 190 ms on 17 December and about 525 ms on 22 December. We think that's down to connection setup or the network, not the voices, so we don't quote it until we can measure it cleanly.

## Hidden split

The audio for about 30% of clips is never published. Scores include these clips. Their *text* isn't secret: every clip is a line from the public script (`data/prompts/prompts.csv`), and the transcripts each service returned are in `results/`. So the hidden split protects against tuning on the public recordings, not on the sentences. If a service suddenly does much better on public clips than hidden ones, that's a sign of tuning on the public audio.

## Known limitations

- About 250 clips is small. Treat differences inside the confidence intervals as ties.
- Volunteer speakers are not a representative sample of Sri Lanka (age, region, accent).
- Number and word-splitting rules (v2) were added after seeing results. Both versions are published. Other formatting choices, such as "5 lakhs" versus "5,00,000", still count as errors.
- Only 3 speakers, each reading the same 60 lines. One speaker (spk03) is much harder for every service in Sinhala, so Sinhala averages swing with that speaker.
- Round-trip CER is not naturalness. A human listening panel is planned for v1.0.
- Provider models change without notice. Every result row records the date and versions; results are a snapshot.

## Before publishing a number

- [ ] The fake agent check passed in the same session (overhead small and steady).
- [ ] Every service with more than 10% failed clips is investigated, not just reported.
- [ ] Surprising winners and losers are listened to by a person (`--save-audio`).
- [ ] Prices are filled in from the pricing pages on the run date.
- [ ] Model names and regions are recorded in the write-up.
