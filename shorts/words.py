"""When each word of a recording is said: `python -m shorts.words take.wav hi` prints [[word, start, end], ...].

It's Whisper, on this machine's CPU (faster-whisper), in an environment of its own (`words`, SHORTS_WORDS_PYTHON): only
`GeminiVoice` asks it, to cut one take into its lines (`voice.cuts_by_words`). Free: the model downloads once.
"""

import json
import sys

MODEL = "large-v3-turbo"  # about 1.6 GB: smaller ones mishear Hindi


def main() -> None:
    from faster_whisper import WhisperModel

    recording, language = sys.argv[1:3]
    heard, _ = WhisperModel(MODEL, device="cpu", compute_type="int8").transcribe(
        recording, language=language, word_timestamps=True, condition_on_previous_text=False
    )
    words = [(word.word.strip(), round(word.start, 3), round(word.end, 3)) for part in heard for word in part.words or []]
    print(json.dumps(words, ensure_ascii=False))


if __name__ == "__main__":
    main()
