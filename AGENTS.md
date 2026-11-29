# AGENTS.md

Vietnamese text-to-speech using VieNeu-TTS v3 Turbo (`vieneu` SDK). Runs on **CPU only, 16 GB RAM**.

## Constraints

- No GPU. Never add CUDA, `--extra cuda`, or GPU Docker profiles.
- Do not install PyTorch. The CPU path is torch-free (ONNX Runtime).
- Keep the default `fp32`. Only use `Vieneu(precision="int8")` if the CPU supports VNNI; otherwise audio can be garbled.
- Pin the `vieneu` version in `pyproject.toml`.

## Commands

```bash
uv sync                 # install (CPU)
uv run vieneu-web       # web UI, http://127.0.0.1:7860
```

## Code rules

- Create one `Vieneu()` instance at startup and reuse it (loading takes seconds).
- Split long text into sentences, synthesize each, then concatenate.
- Normalize input first (numbers, dates, units, abbreviations).
- Output is 48 kHz; do not resample unless required.
- Use temperature ~0.8.
- Do not pass `style`; v3 Turbo ignores it. Pick a `voice` instead (default: `Minh Quân`; list with `tts.list_preset_voices()`).
- `infer_batch()` is sequential on CPU; do not rely on it for speed.
- Do not use v1/v2 models (deprecated).

## Voice cloning

Only clone voices with the owner's permission. Do not commit reference clips of real people without consent.

## Done when

- A sample `.wav` plays and is 48 kHz.
- A sentence with numbers and an English word inside Vietnamese text sounds correct.
- A long paragraph has no gaps between chunks.

## Reference

Model card: https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo