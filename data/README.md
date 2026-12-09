# data/

| File | What it is |
| --- | --- |
| `manifest.jsonl` | The list of test clips (create it from `manifest.example.jsonl`). Text only; audio lives on Hugging Face. |
| `manifest.example.jsonl` | Four example lines showing the format. |
| `prompts/prompts.csv` | Recording script. Starter examples, please review the wording before recording. |
| `lexicon/code_mixed.tsv` | Spelling variants of English words in Sinhala script, used by the mixed error rate. |
| `consent_form.md` | Template consent form for volunteer speakers. |

Audio goes in `data/audio/` (ignored by Git) or wherever `SVBENCH_DATA_DIR` points.
