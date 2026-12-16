"""Video and PCM helpers built on PyAV (ships with faster-whisper), so no ffmpeg binary is needed."""

from __future__ import annotations

import io
import wave
from pathlib import Path

import av
import numpy as np

CALL_RATE = 48000       # what Telegram calls use
STT_RATE = 16000


def decode_pcm(source, rate: int) -> np.ndarray:
    """Any audio (path, bytes) -> mono int16 at ``rate``. Empty array when there is no audio track."""
    src = io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else str(source)
    out = []
    with av.open(src) as box:
        if not box.streams.audio:
            return np.zeros(0, np.int16)
        rs = av.AudioResampler(format="s16", layout="mono", rate=rate)
        for frame in box.decode(audio=0):
            out += [f.to_ndarray().reshape(-1) for f in rs.resample(frame)]
        out += [f.to_ndarray().reshape(-1) for f in rs.resample(None)]
    return np.concatenate(out).astype(np.int16) if out else np.zeros(0, np.int16)


class Mp3Stream:
    """MP3 bytes in, PCM out, chunk by chunk: speech starts before the whole sentence has been synthesised."""

    def __init__(self, rate: int = CALL_RATE):
        self.codec, self.rs = av.CodecContext.create("mp3", "r"), av.AudioResampler(format="s16", layout="mono", rate=rate)

    def feed(self, data: bytes) -> np.ndarray:
        out = []
        for packet in self.codec.parse(data):          # an empty chunk flushes the parser
            for frame in self.codec.decode(packet):
                out += [f.to_ndarray().reshape(-1) for f in self.rs.resample(frame)]
        return np.concatenate(out).astype(np.int16) if out else np.zeros(0, np.int16)


def write_wav(path, pcm: np.ndarray, rate: int = STT_RATE) -> str:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.asarray(pcm, np.int16).tobytes())
    return str(path)


def voice_note(pcm: np.ndarray) -> tuple[bytes, int, bytes]:
    """48 kHz PCM -> (Ogg/Opus file, seconds, the 100 little bars Telegram draws)."""
    pcm, box = np.asarray(pcm, np.int16), io.BytesIO()
    with av.open(box, "w", format="ogg") as out:
        st = out.add_stream("libopus", rate=CALL_RATE, layout="mono")
        st.bit_rate = 32000
        for i in range(0, len(pcm), 960):
            f = av.AudioFrame.from_ndarray(np.pad(pcm[i:i + 960], (0, max(0, 960 - len(pcm[i:i + 960])))).reshape(1, -1), format="s16", layout="mono")
            f.sample_rate, f.pts = CALL_RATE, i
            out.mux(st.encode(f))
        out.mux(st.encode(None))
    peaks = np.array([np.abs(x.astype(np.int32)).max() if len(x) else 0 for x in np.array_split(pcm, 100)], float)
    return box.getvalue(), max(1, round(len(pcm) / CALL_RATE)), bytes((peaks / max(peaks.max(), 1) * 31).astype(np.uint8))


def loudness(pcm: np.ndarray) -> float:
    return float(np.percentile(np.abs(np.asarray(pcm, np.float32)), 99.7)) if len(pcm) else 0.0


def level(pcm: np.ndarray, peak: int = 22000, most: float = 12.0) -> np.ndarray:
    """Phones send quiet speech; recognition wants it near full scale. One click must not decide the gain, hence the percentile."""
    x = np.asarray(pcm, np.float32)
    if not len(x):
        return np.asarray(pcm, np.int16)
    x = x - x.mean()
    top = float(np.percentile(np.abs(x), 99.7))
    return np.clip(x * min(most, peak / top if top > 1 else 1.0), -32000, 32000).astype(np.int16)


def has_speech(pcm: np.ndarray) -> bool:
    """Silero voice detector (ships with faster-whisper) on one 16 kHz utterance."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    x = np.asarray(pcm, np.float32) / 32768.0
    return bool(get_speech_timestamps(x, VadOptions(threshold=0.4, min_speech_duration_ms=150, min_silence_duration_ms=300)))


def video_digest(path, out_dir, count: int = 6) -> dict:
    """Evenly spaced JPEG frames plus the audio track as WAV, so a model that only sees pictures and text gets the video."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem, frames, seconds = Path(path).stem, [], 0.0
    with av.open(str(path)) as box:
        if box.duration:
            seconds = box.duration / av.time_base
        if box.streams.video:
            v = box.streams.video[0]
            v.thread_type = "AUTO"
            n = max(1, min(count, int(seconds // 2) + 1 if seconds else count))
            for i in range(n):
                if seconds:
                    box.seek(int(seconds * (i + 0.5) / n * av.time_base), backward=True)
                frame = next(box.decode(video=0), None)
                if frame is None:
                    break
                img = frame.to_image()
                img.thumbnail((1280, 1280))
                f = out_dir / f"{stem}_kadr{i + 1}.jpg"
                img.save(f, "JPEG", quality=82)
                frames.append(str(f))
                if not seconds and i + 1 >= n:
                    break
    pcm = decode_pcm(path, STT_RATE)
    audio = None
    if len(pcm) > STT_RATE // 2 and float(np.abs(pcm).max()) > 300:
        audio = write_wav(out_dir / f"{stem}_ovoz.wav", pcm)
    return {"seconds": round(seconds, 1), "frames": frames, "audio": audio}


class Segmenter:
    """Cuts a live 16 kHz stream into utterances with an adaptive energy gate.

    ``feed`` returns a finished utterance or None. ``speaking`` turns true after ~250 ms of speech (used for barge-in)."""

    BLOCK = STT_RATE // 50          # 20 ms

    def __init__(self, end_ms: int = 700, min_ms: int = 350, max_s: int = 30):
        self.end, self.min, self.max = end_ms // 20, min_ms // 20, max_s * 50
        self.floor, self.top = 30.0, 0.0
        self.reset()

    def reset(self) -> None:
        self.rest = np.zeros(0, np.int16)
        self.draft, self.draft_voiced, self.same = None, -1, False
        self.pre, self.buf, self.voiced, self.quiet, self.speaking = [], [], 0, 0, False

    def feed(self, pcm: np.ndarray):
        data, done = np.concatenate([self.rest, pcm]), None
        n = len(data) // self.BLOCK
        self.rest = data[n * self.BLOCK:]
        for i in range(n):
            b = data[i * self.BLOCK:(i + 1) * self.BLOCK]
            rms = float(np.sqrt(np.mean(b.astype(np.float32) ** 2)))
            self.top = max(self.top * 0.9998, rms)      # the owner's own level; halves in about a minute
            loud = rms > max(90.0, self.floor * 3.0, self.top * 0.06)       # low on purpose: has_speech() rejects noise later
            if not loud:
                self.floor += (rms - self.floor) * (0.05 if rms > self.floor else 0.2)
                self.floor = max(20.0, self.floor)
            if not self.buf:
                self.pre = (self.pre + [b])[-15:]           # 300 ms lead-in so the first syllable survives
                if loud:
                    self.voiced += 1
                    if self.voiced >= 3:
                        self.buf, self.pre, self.quiet = self.pre, [], 0
                else:
                    self.voiced = max(0, self.voiced - 1)
                continue
            self.buf.append(b)
            self.voiced += loud
            self.quiet = 0 if loud else self.quiet + 1
            self.speaking = self.voiced >= 12
            if self.quiet == 18 and self.voiced >= self.min and self.draft_voiced < 0:     # probably finished: recognition can
                # start already. Once per sentence: a guess that proves wrong costs two seconds of the processor.
                self.draft, self.draft_voiced = np.concatenate(self.buf), self.voiced
            if self.quiet >= self.end or len(self.buf) >= self.max:
                if self.voiced >= self.min:
                    done, self.same = np.concatenate(self.buf), self.voiced == self.draft_voiced
                self.pre, self.buf, self.voiced, self.quiet, self.speaking = [], [], 0, 0, False
                self.draft_voiced = -1
        return done
