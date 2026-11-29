"""Local Gradio web UI, launched by ``uv run vieneu-web``."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

import gradio as gr

from .chunking import split_into_chunks
from .engine import TEMPERATURE, default_voice, preset_voices, save_wav, synthesize
from .text_normalize import normalize

OUTPUT_DIR = Path("outputs")


def _generate(text: str, voice: str, temperature: float) -> tuple[str, str]:
    if not text or not text.strip():
        raise gr.Error("Vui lòng nhập văn bản cần đọc.")

    audio = synthesize(text, voice=voice, temperature=float(temperature))
    path = save_wav(audio, OUTPUT_DIR / f"tts-{uuid.uuid4().hex[:12]}.wav")
    chunks = split_into_chunks(normalize(text))
    listing = "\n".join(f"{index}. {chunk}" for index, chunk in enumerate(chunks, start=1))
    return str(path), listing


def main() -> None:
    voices = preset_voices()  # loads the single model instance at startup
    initial_voice = default_voice(voices)

    with gr.Blocks(title="Vietnamese TTS — VieNeu-TTS v3 Turbo") as demo:
        gr.Markdown(
            "# Vietnamese TTS\n"
            "CPU-only · 48 kHz · VieNeu-TTS v3 Turbo\n"
            f"Giọng mặc định: **{initial_voice}**"
        )
        text = gr.Textbox(
            label="Văn bản",
            lines=6,
            placeholder="Nhập tiếng Việt, có thể pha tiếng Anh: Họp lúc 14:30 với đội AI...",
        )
        voice = gr.Dropdown(choices=voices, value=initial_voice, label="Giọng")
        temperature = gr.Slider(0.2, 1.2, value=TEMPERATURE, step=0.1, label="Temperature")
        generate = gr.Button("Tạo giọng nói", variant="primary")
        audio_out = gr.Audio(label="Kết quả", type="filepath")
        chunks_out = gr.Textbox(label="Các đoạn đã tổng hợp", lines=4, interactive=False)

        generate.click(
            fn=_generate,
            inputs=[text, voice, temperature],
            outputs=[audio_out, chunks_out],
        )

    port = int(os.environ.get("GRADIO_SERVER_PORT", "7860"))
    demo.launch(server_name="127.0.0.1", server_port=port)


if __name__ == "__main__":
    main()
