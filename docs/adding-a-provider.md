# Adding a provider

Most providers can be added without writing Python, as long as [LiveKit Agents has a plugin](https://docs.livekit.io/agents/models/) for them.

## Speech-to-text or text-to-speech

1. Install the plugin if it isn't already in `pyproject.toml`, for example `uv add "livekit-agents[deepgram]~=1.9"`.
2. Copy an existing file, for example `configs/stt/azure.yaml`, to `configs/stt/<name>.yaml`.
3. Fill it in:

```yaml
id: deepgram-nova3            # unique, shows on the leaderboard
kind: stt
provider: deepgram            # imports livekit.plugins.deepgram
class: STT                    # livekit.plugins.deepgram.STT
label: Deepgram Nova-3
language_option: language     # the keyword argument the plugin uses for language
languages:                    # only list lanes the service claims to support
  en: en-IN
options:                      # any other keyword arguments for the plugin
  model: nova-3
mode: stream                  # or batch
price_usd_per_min: null       # from the provider's pricing page, on the run date
```

4. Put the provider's API key in `.env` (the variable name is in the plugin's docs) and add it to `.env.example` and `docs/api-keys.md`.
5. Smoke test: `uv run svbench stt --service deepgram-nova3 --limit 5 --no-phone`.
6. Open a pull request with the YAML, the doc change, and the smoke test output.

**Tips**

- If the service doesn't claim Sinhala support, list only `en`. A service is never scored on a lane it doesn't claim.
- For TTS where the voice determines the language (like Azure), set `language_option: voice` and map each lane to a voice name.
- A service reachable through an OpenAI-compatible API (for example a self-hosted Whisper server) can use `provider: openai` with `base_url` in `options`.

## A whole pipeline

Create `configs/pipelines/<id>.yaml` naming one STT, LLM and TTS by file name, or a `realtime` model. Copy `p1-azure.yaml`. Keep `instructions` and `greeting` identical to the other pipelines, so the comparison stays fair.

## If there's no LiveKit plugin yet

That's a great upstream contribution. Write the plugin for [livekit/agents](https://github.com/livekit/agents) following its contributing guide, then add the YAML here.
