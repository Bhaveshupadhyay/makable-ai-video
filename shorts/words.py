"""When each word of a recording is said: `python -m shorts.words take.wav hi` prints [[word, start, end], ...]. The
recording is 16 kHz mono 16-bit WAV (`voice.heard_words` makes it one).

It's Whisper, on this machine's CPU (faster-whisper), in an environment of its own (`words`, SHORTS_WORDS_PYTHON): only
`GeminiVoice` asks it, to cut one take into its lines (`voice.cuts_by_words`). Free: the model downloads once.
"""

import json
import sys
import wave

MODEL = "large-v3-turbo"  # about 1.6 GB: smaller ones mishear Hindi


def main() -> None:
    import numpy
    from faster_whisper import WhisperModel

    recording, language = sys.argv[1:3]
    # read here, not by faster-whisper: its PyAV breaks with PyAV's newer versions (2026-11-30)
    with wave.open(recording) as sound:
        samples = numpy.frombuffer(sound.readframes(sound.getnframes()), numpy.int16).astype(numpy.float32) / 32768
    heard, _ = WhisperModel(MODEL, device="cpu", compute_type="int8").transcribe(
        samples, language=language, word_timestamps=True, condition_on_previous_text=False
    )
    words = [(word.word.strip(), round(word.start, 3), round(word.end, 3)) for part in heard for word in part.words or []]
    print(json.dumps(words, ensure_ascii=False))


if __name__ == "__main__":
    main()
