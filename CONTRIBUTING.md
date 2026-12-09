# Contributing

Thanks for wanting to help! Any contribution is welcome: a typo, a new provider, a better normalisation rule, or a voice recording.

## Ways to help

- **Lend your voice.** See [docs/recording-guide.md](docs/recording-guide.md).
- **Add a provider.** Usually just a YAML file: [docs/adding-a-provider.md](docs/adding-a-provider.md).
- **Improve the code-mixed lexicon.** Seen a service write an English word in Sinhala script in a way we don't accept yet? Add a line to `data/lexicon/code_mixed.tsv`.
- **Challenge the method.** If you think a rule is unfair to some service, open an issue explaining why. Disagreement makes the benchmark better.

## Development setup

```bash
uv sync --extra providers --extra dev
uv run pytest -q
uv run ruff check src tests
uv run ruff format src tests
```

Tests never call paid APIs, so they run without any keys.

## Ground rules

- Never commit `.env`, keys, or audio from anyone who hasn't signed the consent form.
- Never use customer call audio, from any company.
- A change to scoring (`metrics/`) needs a test and a note in `docs/methodology.md`, because it changes every past number.
- Results files in `results/` are append-only. Fix the scorer and rerun `svbench report`; don't edit raw rows.
- Be kind. Many contributors are new to open source.
