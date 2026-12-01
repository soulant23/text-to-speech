# AGENTS.md

Local Vietnamese TTS web app: VieNeu-TTS v3 Turbo (`vieneu==3.8.5`), CPU-only, torch-free, 48 kHz. Keep that version pinned in `pyproject.toml`.

## Hard constraints

- No GPU/CUDA: never add `--extra cuda`, CUDA deps, or GPU Docker profiles.
- Do not install PyTorch; synthesis runs on ONNX Runtime (CPU).
- Stay on `fp32`. `int8` requires a VNNI-capable CPU and can garble audio otherwise.
- No v1/v2 models or Nano mode. v3 Turbo ignores `style` — select a `voice` instead.
- Preserve 48 kHz output; don't resample. Clone voices only with the owner's consent, and label released AI-generated audio.

## Commands

```bash
uv sync                                       # install; use `python -m uv ...` if uv is not on PATH
uv run vieneu-web                             # UI at 127.0.0.1:7860; override with GRADIO_SERVER_PORT
uv run python -m unittest discover -s tests    # fast unit tests; never load the model
uv run python -m unittest discover -s tests -p "test_chunking.py"   # single test file
uv run python scripts/verify.py               # loads model, writes outputs/verify-*.wav, asserts 48 kHz
python -m uv run python -m crawl_app.cli TIFU --output outputs/tifu.jsonl   # Reddit public .json -> JSONL
python -m uv run python -m crawl_app.cli TIFU --source pullpush --output outputs/tifu.jsonl   # works here
```

- PowerShell port override: `$env:GRADIO_SERVER_PORT=7861; uv run vieneu-web` (useful if 7860 is reserved).
- `uv` is not on PATH here; use `python -m uv ...`. The `reddit-crawl` script is blocked by Windows App Control — invoke `python -m crawl_app.cli` instead.
- `verify.py` needs internet on first run to fetch Hugging Face weights. `outputs/` is gitignored.

## Non-obvious wiring

- `src/tts_app/engine.py`: `get_engine()` is `@lru_cache(maxsize=1)` — create and reuse one `Vieneu()`. All `infer()` calls are serialized by `_infer_lock` (CPU handles roughly one real-time stream); don't parallelize inference.
- Pipeline: normalize → chunk (max 180 chars, fragments <24 chars merged) → infer each chunk → trim leading/trailing silence → 0.08 s pause → concat at 48 kHz PCM_16. `synthesize(..., chunk=False)` skips splitting.
- `preset_voices()` returns voice **IDs** (the SDK yields `(label, id)` pairs); pass IDs to `infer`, not display labels. `DEFAULT_VOICE = "Minh Quân"` is only a preference: `default_voice()` falls back to the first available ID, and pinned 3.8.5 starts with `Adam bữa`. Don't hardcode a label.
- Default temperature is `0.8`; `infer_batch()` is sequential on CPU, not a speedup.
- `src/crawl_app/` is the Reddit crawler package: `fetch_stories()` returns typed `Story` records and `write_jsonl()` persists them. Score/selftext/NSFW filters are local — Reddit's listing endpoint does not filter. Importing has no network side effects; the old scratch script's defaults live in `crawl.py` and `fetch_reddit_stories()`.
- Public Reddit `.json` is IP-blocked here (HTTP 403 "blocked by network security", regardless of `REDDIT_USER_AGENT`); `--source pullpush` is the working live fallback. PullPush data lags weeks and its scores/selftexts are scrape-time snapshots. CLI timeframe/filter defaults are source-aware: Reddit keeps the Shorts values, PullPush uses `all` with no score/length limits. OAuth would need registered app credentials.

## Done when

`uv run python scripts/verify.py` produces three audible 48 kHz WAVs (basic Vietnamese, mixed numbers/English/date, long paragraph) with no gaps at chunk joins; listen to confirm pronunciation.

## Reference

https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo
