"""Generate the three acceptance samples required by AGENTS.md."""
from __future__ import annotations

from pathlib import Path

import soundfile as sf

from tts_app.engine import SAMPLE_RATE, default_voice, save_wav, synthesize

CASES = {
    "sample": "Xin chào, đây là giọng nói tiếng Việt.",
    "mixed": "Hôm nay là 29/11/2026, lúc 14:30 mình họp với đội AI về voice cloning.",
    "long": (
        "Chào mừng bạn đến với ứng dụng chuyển văn bản thành giọng nói tiếng Việt. "
        "Hôm nay là ngày 29 tháng 11 năm 2026, chúng ta sẽ cùng nhau thử nghiệm. "
        "Cuộc họp bắt đầu lúc 14:30 và kéo dài khoảng 45 phút. "
        "Phiên bản mới hỗ trợ cả tiếng Anh lẫn tiếng Việt trong cùng một câu. "
        "Nếu nghe thấy giọng đọc bị ngắt quãng, hãy báo cho đội phát triển ngay."
    ),
}


def main() -> None:
    voice = default_voice()
    for name, text in CASES.items():
        audio = synthesize(text, voice=voice)
        path = save_wav(audio, Path("outputs") / f"verify-{name}.wav")
        info = sf.info(path)
        assert info.samplerate == SAMPLE_RATE, f"{name}: {info.samplerate} Hz, expected {SAMPLE_RATE}"
        assert info.duration > 0, f"{name}: empty audio"
        print(f"{name}: {path} | {info.samplerate} Hz | {info.duration:.2f}s")
    print(f"voice={ascii(voice)}; all samples verified at {SAMPLE_RATE} Hz")


if __name__ == "__main__":
    main()
