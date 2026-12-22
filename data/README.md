# data/

| File | What it is |
| --- | --- |
| `manifest.jsonl` | The list of test clips (create it from `manifest.example.jsonl`). Text only. The audio isn't in Git; the public share will go on Hugging Face later. |
| `manifest.example.jsonl` | Four example lines showing the format. |
| `prompts/prompts.csv` | Recording script: 60 lines, 20 per lane, across banking, delivery, telco, appointments, utilities, insurance, travel and short "general" turns. Review the wording before recording. |
| `lexicon/code_mixed.tsv` | Spelling variants of English words in Sinhala script, used by the mixed error rate. |
| `consent_form.md` | Template consent form for volunteer speakers. |

Audio goes in `data/audio/` (ignored by Git) or wherever `SVBENCH_DATA_DIR` points.

## Adding recordings

Put one speaker's files in a folder and run:

```
uv run svbench import-recordings path/to/folder --numbered --speaker spk02   # files numbered 1..60 in script order
uv run svbench import-recordings path/to/folder                              # files named like spk07_mx-003.m4a
```

Add `--dry-run` first to see which file becomes which clip. The command converts each file to 16 kHz mono WAV in `data/audio/<lane>/`, adds it to `manifest.jsonl` with the script line as its transcript, and puts about 30% of clips in the hidden split (chosen by a hash of the clip id, so it never changes). Then listen to the clips and fix any transcript where the speaker changed the words.

`manifest.pilot.jsonl` keeps the first four test clips from before the full script existed. They aren't used in results.

