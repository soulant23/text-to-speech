# Vietnamese TTS

Local Vietnamese text-to-speech web app powered by **VieNeu-TTS v3 Turbo** (`vieneu` SDK). CPU-only, torch-free, 48 kHz output.

## Requirements

- CPU-only machine, 16 GB RAM. No GPU/CUDA required or supported here.
- Python 3.11–3.13. `uv` manages the environment and downloads a compatible Python if needed.
- Internet access on first run to download the model weights from Hugging Face.

## Setup

If uv isn't on PATH, use python -m uv ....

```bash
uv sync
```

This uses the pinned `vieneu==3.8.5` and installs everything else (Gradio, ONNX Runtime, numpy, soundfile). PyTorch is deliberately not installed.

If `uv` is not on your PATH (e.g. it was installed with `python -m pip install uv`), use `python -m uv` in place of `uv` below.

## Run the web UI

```bash
uv run vieneu-web
```

Open **http://127.0.0.1:7860**. If Windows has reserved that port, override it: `GRADIO_SERVER_PORT=7861 uv run vieneu-web` (PowerShell: `$env:GRADIO_SERVER_PORT=7861; uv run vieneu-web`).

1. Type Vietnamese text — English words, numbers, dates and times are accepted and normalized automatically.
2. Pick a voice from the dropdown. The list comes from `tts.list_preset_voices()`; it changes between SDK versions (`vieneu==3.8.5` starts with `Adam bữa`).
3. Leave temperature at ~`0.8` for the most stable output.
4. Click **Tạo giọng nói**. The audio plays in the browser and can be downloaded; the WAV is also saved under `outputs/`.

## Use it from Python

```python
from tts_app.engine import default_voice, preset_voices, save_wav, synthesize

print(preset_voices())
audio = synthesize("Họp lúc 14:30 với đội AI.", voice=default_voice())
save_wav(audio, "outputs/example.wav")  # 48 kHz, 16-bit PCM
```

`synthesize()` normalizes the text, splits it into sentence-sized chunks, synthesizes each on the single reused model instance, and concatenates them with a short consistent pause.

## Verify

```bash
uv run python scripts/verify.py
```

Generates three WAVs in `outputs/` (basic Vietnamese, mixed Vietnamese/English with numbers and a date, and a long paragraph) and asserts each is 48 kHz. Listen to them to confirm natural sound and no gaps at chunk boundaries.

## Tests

```bash
uv run python -m unittest discover -s tests
```

Unit tests cover number/date/unit normalization and sentence chunking; they do not load the model.

## Project layout

```
pyproject.toml          pinned dependency + vieneu-web entry point
src/tts_app/
  engine.py             single Vieneu() instance, synthesis, WAV output
  text_normalize.py     numbers, dates, times, units, abbreviations
  chunking.py           sentence splitting and short-fragment merging
  web.py                Gradio UI at 127.0.0.1:7860
scripts/verify.py       acceptance samples from AGENTS.md
tests/                  pure unit tests (no model needed)
outputs/                generated WAVs (gitignored)
```

## Notes

- The engine stays on fp32, the highest-fidelity CPU path. `int8` is intentionally not enabled: it requires a VNNI-capable CPU and can produce garbled audio otherwise.
- No `style` argument is passed — v3 Turbo ignores it; choose a voice instead.
- v1/v2 models and Nano mode are not used.
- Voice cloning is not exposed in the UI. Only clone a voice with the owner's permission, and label publicly released AI-generated audio.

## Reference

Model card: https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo
# text-to-speech
