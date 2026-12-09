# results/

Raw benchmark output, one JSON Lines file per run: `results/<date>/<bench>-<run_id>.jsonl`.
Each line is one measurement (one clip through one service, or one conversational turn), with the
raw transcript or timing, not just a score. `svbench report` reads these and writes
`leaderboard.md` and `leaderboard.csv` here.

Please don't edit raw files by hand. If a score is wrong, fix the scorer and rerun the report.
Audio saved during runs (`tts-audio-*`, `e2e-audio-*`) and agent-side metrics are git-ignored.
