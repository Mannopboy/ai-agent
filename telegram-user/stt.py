"""Fast speech-to-text for live calls, on the same Whisper model Hermes uses for voice messages.

Whisper always encodes a 30 s window, which for a 3 s sentence is mostly silence and takes 6 s on a laptop. Encoding only
the sentence plus ``PAD`` seconds of silence takes ~2 s with the same words. Less padding makes the model repeat itself."""

from __future__ import annotations

import logging
import re
import threading

import numpy as np

logger = logging.getLogger(__name__)
RATE, PAD, MAX_S = 16000, 8, 29
UNCLEAR, SURE, CLEAR = "?", -0.55, -0.15       # real sentences of the owner score -0.05 .. -0.35; below SURE the words are guesses
_lock = threading.Lock()


def model():
    """Hermes' cached model (loads it when needed), so calls and voice messages share one copy in memory."""
    from speech.transcription.transcriber import _get_or_load_local_model, _load_stt_config, _touch_transcription_time
    cfg = _load_stt_config().get("local") or {}
    _touch_transcription_time()
    return _get_or_load_local_model(cfg["model"], cfg), str(cfg.get("initial_prompt") or "")


def unrepeat(text: str) -> str:
    """'a b c. a b c. a b c.' -> 'a b c.': the usual way Whisper fails on a short sentence."""
    w = text.split()
    key = [re.sub(r"\W", "", x.lower()) for x in w]
    for n in range(2, len(w) // 2 + 1):
        if all(key[i] == key[i % n] for i in range(len(w) // n * n)) and key[len(w) // n * n:] == key[:len(w) % n]:
            return " ".join(w[:n])
    return text


def transcribe(pcm: np.ndarray, m=None, hint: str = "", language: str = "uz", beam: int = 3) -> str:
    import ctranslate2
    from faster_whisper.tokenizer import Tokenizer
    if m is None:
        m, hint = model()
    with _lock:
        x = np.asarray(pcm[:RATE * MAX_S], np.float32) / 32768.0
        seconds = len(x) / RATE
        frames = min(3000, int((seconds + PAD) * 50) * 2)
        f = m.feature_extractor(np.concatenate([x, np.zeros(RATE * PAD, np.float32)]), padding=0)[:, :frames]
        enc = m.model.encode(ctranslate2.StorageView.from_array(np.ascontiguousarray(f[None].astype(np.float32))))
        tk = Tokenizer(m.hf_tokenizer, True, task="transcribe", language=language)
        start = [*tk.sot_sequence, tk.no_timestamps]
        prev = [tk.sot_prev, *tk.encode(" " + hint.strip())[:100]] if hint.strip() else []
        r = m.model.generate(enc, [prev + start], beam_size=beam, num_hypotheses=beam, return_scores=True, repetition_penalty=1.05, suppress_blank=True,
                             return_no_speech_prob=True, max_length=min(440, len(prev) + len(start) + 20 + int(seconds * 12)))[0]
        logger.info("[stt] %.1f s, score %.2f, no-speech %.2f", seconds, r.scores[0], r.no_speech_prob)
        if r.no_speech_prob > 0.8:
            return ""
        if r.scores[0] < SURE:
            return UNCLEAR
        text = unrepeat(tk.decode(r.sequences_ids[0]).strip())
        said, known = set(re.findall(r"\w+", text.lower())), set(re.findall(r"\w+", hint.lower()))
        if len(said) >= 5 and said <= known:                            # noise read back as our own hint
            return ""
        if r.scores[0] > CLEAR:
            return text
        # not sure: let the agent see how else it may have sounded
        key = lambda t: re.sub(r"\W", "", t.lower())
        seen, other = {key(text)}, []
        for ids in r.sequences_ids[1:]:
            t = unrepeat(tk.decode(ids).strip())
            if key(t) not in seen:
                seen.add(key(t))
                other.append(t)
        return f"{text} {{yoki: {' | '.join(other)}}}" if other else text
