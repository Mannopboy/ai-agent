"""Telegram voice calls for the user account: ring the owner, pick up the owner's calls, talk.

Owner speech -> 16 kHz -> utterance -> local speech-to-text -> ``on_speech(uid, text, opening)``
Agent reply  -> ``say(uid, text)`` -> Edge TTS -> 48 kHz PCM -> call

Only owners are answered. Anybody else's call is left ringing untouched: the same account may be open on another
laptop for another owner, so declining here would hang up on them.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
import time
from pathlib import Path
from typing import Awaitable, Callable, Optional

import numpy as np

from . import human, media, prefs, stt, voice as speech

logger = logging.getLogger(__name__)
FRAME = media.CALL_RATE // 100              # 10 ms of samples, the unit the call engine expects
MAX_CALL = 30 * 60
IDLE_ASK, IDLE_END = 45, 20
FILLER_AFTER, STILL_EVERY = 1.8, 25
BARGE_IN = 1.2                              # seconds of real speech that make us stop talking; "allo" or "ha" must not
GREETING = "Allo, eshitaman."       # default pickup line; the owner can change it from chat (telegram_set_greeting), kept in prefs
STILL_HERE, AGAIN = "Ha, eshitaman.", "Kechirasiz, yaxshi eshitmadim. Qaytarib yuborasizmi?"
FILLERS = ("Xo'p, hozir.", "Bir soniya.", "Xo'p bo'ladi, hozir qarayman.")
INTRO = "Assalomu alaykum. Men sun'iy intellekt yordamchisiman, sizga bir xabar yetkazmoqchiman."
REPLY, THANKS = "Javobingiz bo'lsa, ayting, yetkazib qo'yaman.", "Rahmat, yetkazaman. Xayr, salomat bo'ling."
FIXED = (GREETING, STILL_HERE, AGAIN, *FILLERS, INTRO, REPLY, THANKS)
WHY = {"TimedOutAnswer": "no_answer", "CallDeclined": "declined", "CallBusy": "declined", "CallDiscarded": "declined", "UserPrivacyRestrictedError": "privacy"}


class Call:
    def __init__(self, uid: int, opening: str = ""):
        self.uid, self.opening = uid, opening       # opening = what we phoned about, given to the agent once
        self.out, self.inbox = bytearray(), bytearray()
        self.got = self.peak = self.said = 0        # samples received, loudest one, voiced frames sent: for the log
        self.seg = media.Segmenter()
        self.started = self.last = time.monotonic()
        self.turn = 0                               # bumped on barge-in: queued speech of older turns is dropped
        self.waiting: Optional[asyncio.Task] = None
        self.hearing: asyncio.Queue = asyncio.Queue()
        self.speaking = asyncio.Lock()
        self.fillers, self.loud, self.sorry = -1, 0, 0.0        # loud = level of the owner's clearest sentence so far
        self.drafting: Optional[asyncio.Task] = None
        self.pending: Optional[np.ndarray] = None       # being recognised right now
        self.guest, self.notes, self.thinking = False, [], False        # guest: somebody who is not an owner; only listened to, never obeyed
        self.vp_drops, self.vp_off = 0, False       # voiceprint (ADR-009): consecutive 'not the owner' drops; fail open after a few
        self.busy = self.asked = self.closing = False
        self.ended = asyncio.Event()
        self.tasks: list[asyncio.Task] = []


class Phone:
    def __init__(self, client, owners: frozenset[int], on_speech: Callable[[int, str, str], Awaitable[None]],
                 voice: str = "uz-UZ-MadinaNeural", engine=None, tts=None, stt=None):
        self.client, self.owners, self.on_speech, self.voice = client, owners, on_speech, voice
        self._engine, self._tts, self._stt = engine, tts or self._edge, stt or self._local_stt
        self.call: Optional[Call] = None
        self._level = 0.0                           # how loud the owner was in earlier calls
        self._line = speech.Line(voice)
        self._dialing = asyncio.Lock()
        self._ready: dict[str, np.ndarray] = {}     # phrases synthesised ahead, so nobody picks up to silence
        self._keep: set[str] = set()                # the owner's custom greeting parts: kept cached like FIXED, not popped after one use
        self._bg: set[asyncio.Task] = set()

    # ------------------------------------------------------------------ setup
    async def start(self) -> None:
        if self._engine is None:
            from pytgcalls import PyTgCalls
            self._engine = PyTgCalls(self.client)
        self._engine.add_handler(self._on_update)
        await self._engine.start()
        self._spawn(self._prepare(*FIXED))
        self._spawn(self._prime_greeting())             # the owner's custom pickup line, if any

    def _greeting(self) -> str:
        return prefs.get("call_greeting", GREETING)

    async def _prime_greeting(self) -> None:
        """Synthesise the owner's chosen pickup line ahead and keep it cached across calls."""
        parts = human.sentences(human.speakable(self._greeting()))
        self._keep = set(parts)
        await self._prepare(*parts)

    async def set_greeting(self, text: str) -> dict:
        """Save the owner's pickup line and have it ready for the next call."""
        text = (text or "").strip()
        if not text:
            return {"status": "error", "error": "greeting text is empty"}
        saved = prefs.put("call_greeting", text)
        try:
            await self._prime_greeting()
        except Exception as e:
            logger.info("[phone] greeting not pre-rendered: %s", type(e).__name__)
        return {"status": "saved", "greeting": saved}

    async def _prepare(self, *texts: str) -> None:
        for t in texts:
            pcm = await self._tts(t)
            if len(pcm):
                self._ready[t] = pcm

    async def stop(self) -> None:
        if self.call:
            await self.hang_up()
        for t in list(self._bg):
            t.cancel()
        await self._line.close()

    def _spawn(self, coro) -> asyncio.Task:
        t = asyncio.get_running_loop().create_task(coro)
        self._bg.add(t)
        t.add_done_callback(self._bg.discard)
        return t

    def on_call(self, uid: int) -> bool:
        return self.call is not None and self.call.uid == uid and not self.call.guest and not self.call.ended.is_set()

    # ------------------------------------------------------------------ dial / answer / hang up
    async def ring(self, uid: int, text: str, timeout: int = 35) -> str:
        """'answered' | 'busy' | 'declined' | 'no_answer' | 'privacy' | 'failed'. Speaks ``text`` once picked up."""
        if uid not in self.owners:
            return "failed"
        if self.call is not None:
            return "busy"
        async with self._dialing:
            call = Call(uid, text)
            first = human.sentences(human.speakable(text))[:1]
            try:
                await self._prepare(*first)
                await self._open(call, timeout)
            except Exception as e:
                name = type(e).__name__
                logger.info("[phone] outgoing call: %s: %s", name, e)
                return WHY.get(name, "failed")
            finally:
                if self.call is not call:
                    self._ready.pop(first[0] if first else "", None)
        self.say(uid, text)
        return "answered"

    async def deliver(self, uid: int, text: str, timeout: int = 35) -> dict:
        """Phone somebody else, say ``text``, write down the answer. What they say goes back as text and never reaches the agent as an order."""
        async with self._dialing:
            if self.call is not None:
                return {"result": "busy"}
            call = Call(uid)
            call.guest = True
            first = human.sentences(human.speakable(text))[:1]
            try:
                await self._prepare(*first, *(t for t in (INTRO, REPLY, THANKS) if t not in self._ready))
                await self._open(call, timeout)
            except Exception as e:
                logger.info("[phone] call to a contact: %s: %s", type(e).__name__, e)
                return {"result": WHY.get(type(e).__name__, "failed")}
            finally:
                if self.call is not call:
                    self._ready.pop(first[0] if first else "", None)
        said = False
        try:
            for part in (INTRO, text, REPLY):
                await self._speak(call, part, call.turn)
                while call.out and not call.ended.is_set():
                    await asyncio.sleep(0.05)
                if part == text and not call.ended.is_set():
                    said, call.asked, call.notes, call.last = True, True, [], time.monotonic()    # an "allo?" before the message is not an answer
            end = time.monotonic() + 75
            while not call.ended.is_set() and time.monotonic() < end:
                await asyncio.sleep(0.1)
                if call.seg.speaking or call.thinking or not call.hearing.empty():
                    continue
                if time.monotonic() - call.last > (4 if call.notes else 9):
                    break
            if not call.ended.is_set():
                await self._speak(call, THANKS, call.turn)
                while call.out and not call.ended.is_set():
                    await asyncio.sleep(0.05)
                await asyncio.sleep(0.4)
        finally:
            if not call.ended.is_set():
                await self.hang_up()
        rest = [] if call.pending is None else [call.pending]       # they may have hung up right after the last word
        while not call.hearing.empty():
            rest.append(call.hearing.get_nowait()[0])
        if call.seg.buf and call.seg.voiced >= call.seg.min:
            rest.append(np.concatenate(call.seg.buf))
        for pcm in rest if said else []:
            await self._heard(call, pcm, await self._recognise(call, pcm))
        return {"result": "answered" if said else "hung_up", "reply": " ".join(call.notes)}

    async def _answer(self, uid: int) -> None:
        async with self._dialing:
            if self.call is not None:
                return
            t = time.monotonic()
            try:
                await self._open(Call(uid), 30)
                logger.info("[phone] picked up in %.1f s", time.monotonic() - t)
            except Exception as e:
                logger.warning("[phone] could not answer after %.1f s: %s: %s", time.monotonic() - t, type(e).__name__, e)
                return
        self.say(uid, self._greeting())

    async def _connect_voice(self) -> None:
        try:
            await self._line.open()
        except Exception as e:
            logger.info("[phone] speech connection: %s: %s", type(e).__name__, e)

    async def warm(self) -> None:
        """Load the speech model while it rings, not while the owner waits for the first answer."""
        try:
            await asyncio.to_thread(media.has_speech, np.zeros(media.STT_RATE, np.int16))
            if self._stt == self._local_stt:
                await asyncio.to_thread(stt.transcribe, np.zeros(media.STT_RATE, np.int16))     # loads the model and its first-use buffers
            from . import speaker
            if speaker.enrolled():
                await asyncio.to_thread(speaker.embed, np.zeros(media.STT_RATE, np.int16))       # load the voiceprint model while it rings
        except Exception as e:
            logger.warning("[phone] speech model: %s: %s", type(e).__name__, e)

    async def _open(self, call: Call, timeout: int) -> None:
        self._spawn(self.warm())
        if self._tts == self._edge:
            self._spawn(self._connect_voice())
        from pytgcalls.types import CallConfig, ExternalMedia, MediaStream, RecordStream
        from pytgcalls.types.raw import AudioParameters
        fmt = AudioParameters(media.CALL_RATE, 1)
        await self._engine.play(call.uid, MediaStream(ExternalMedia.AUDIO, fmt, video_flags=MediaStream.Flags.IGNORE),
                                CallConfig(timeout=timeout))
        await self._engine.record(call.uid, RecordStream(True, fmt))
        call.started = call.last = time.monotonic()
        call.loud = 0 if call.guest else self._level * 0.5      # so background voices are ignored from the first second
        self.call = call
        logger.info("[phone] call open")
        call.tasks = [self._spawn(self._guard(c(call), call)) for c in (self._pump, self._listen, self._hear, self._watch)]

    async def _guard(self, coro, call: Call) -> None:
        try:
            await coro
        except asyncio.CancelledError:
            raise
        except Exception as e:
            if not call.ended.is_set():
                logger.warning("[phone] call task failed: %s: %s", type(e).__name__, e)
                await self.hang_up()

    async def hang_up(self) -> None:
        call = self.call
        if call is None:
            return
        self._finish(call)
        try:
            await self._engine.leave_call(call.uid)
        except Exception as e:
            logger.debug("[phone] leave: %s", e)

    def _finish(self, call: Call) -> None:
        call.ended.set()
        self._spawn(self._line.close())
        if self.call is call:
            self.call = None
        me = asyncio.current_task()
        for t in [*call.tasks, call.waiting]:
            if t is not None and t is not me:
                t.cancel()
        logger.info("[phone] call closed after %d s; received %.0f s of audio, loudest %d; spoke %.0f s", time.monotonic() - call.started,
                    call.got / media.CALL_RATE, call.peak, call.said / 100)

    # ------------------------------------------------------------------ engine events
    async def _on_update(self, _engine, u) -> None:
        kind = type(u).__name__
        if kind == "StreamFrames":
            call = self.call
            if call and call.uid == u.chat_id and "INCOMING" in str(u.direction):
                for f in u.frames:
                    call.inbox += f.frame
        elif kind == "ChatUpdate":
            S = type(u.status)
            if u.status & S.INCOMING_CALL:
                logger.info("[phone] incoming call, owner: %s, free: %s", u.chat_id in self.owners, self.call is None)
                if u.chat_id in self.owners and self.call is None:
                    self._spawn(self._answer(u.chat_id))
            elif u.status & S.LEFT_CALL and self.call and self.call.uid == u.chat_id:
                self._finish(self.call)

    # ------------------------------------------------------------------ audio out
    async def _pump(self, call: Call) -> None:
        """Feed 10 ms frames by the clock; silence when there is nothing to say (Windows timers are ~15 ms, so catch up)."""
        from pytgcalls.types import Device
        size, quiet, sent, t0 = FRAME * 2, bytes(FRAME * 2), 0, time.monotonic()
        while not call.ended.is_set():
            due = int((time.monotonic() - t0) * 100) + 3
            if due - sent > 50:                     # the PC slept or stalled: do not burst seconds of audio
                sent = due - 3
            while sent < due:
                if call.out:
                    chunk = bytes(call.out[:size]).ljust(size, b"\0")      # pad the tail, or it would sit there forever
                    del call.out[:size]
                    call.said += 1
                    call.last = time.monotonic()
                else:
                    chunk = quiet
                await self._engine.send_frame(call.uid, Device.MICROPHONE, chunk)
                sent += 1
            await asyncio.sleep(0.01)

    def say(self, uid: int, text: str) -> None:
        if self.on_call(uid):
            call = self.call
            call.busy, call.asked = False, False
            if call.waiting:
                call.waiting.cancel()
                call.waiting = None
            self._spawn(self._speak(call, text, call.turn))

    async def _speak(self, call: Call, text: str, turn: int) -> None:
        async with call.speaking:
            for part in human.sentences(human.speakable(text)):
                if call.ended.is_set() or call.turn != turn:
                    return
                pcm = self._ready.get(part) if part in FIXED or part in self._keep else self._ready.pop(part, None)
                wait = time.monotonic() + 15        # never start over the owner's voice: it would only be cut off again
                while call.seg.speaking and time.monotonic() < wait and not call.ended.is_set():
                    await asyncio.sleep(0.05)
                async for piece in self._pieces(part, pcm):
                    if call.turn != turn or call.ended.is_set():
                        return
                    call.out += piece.tobytes()
                    call.last = time.monotonic()
                call.out += bytes(FRAME * 2 * 12)
                while len(call.out) > media.CALL_RATE * 2 * 6 and not call.ended.is_set() and call.turn == turn:
                    await asyncio.sleep(0.1)        # stay at most ~6 s ahead

    async def _pieces(self, text: str, ready: Optional[np.ndarray]):
        """PCM as it becomes available, so the owner hears the first word about a second earlier."""
        if ready is None and self._tts == self._edge:
            dec, got = media.Mp3Stream(), 0
            try:
                async for chunk in self._line.mp3(text):
                    pcm = dec.feed(chunk)
                    got += len(pcm)
                    if len(pcm):
                        yield pcm
                yield dec.feed(b"")
                return
            except Exception as e:
                logger.warning("[phone] speech synthesis failed: %s", e)
                if got:
                    return
        yield ready if ready is not None else await self._tts(text)

    async def read_out(self, text: str) -> np.ndarray:
        """A whole text as one piece of speech (for a voice message)."""
        parts = [await self._tts(t) for t in human.sentences(human.speakable(text, 2000))]
        return np.concatenate([x for p in parts if len(p) for x in (p, np.zeros(media.CALL_RATE // 5, np.int16))]) if any(len(p) for p in parts) else np.zeros(0, np.int16)

    async def _edge(self, text: str) -> np.ndarray:
        import edge_tts
        for attempt in (1, 2):
            try:
                mp3 = b"".join([c["data"] async for c in edge_tts.Communicate(text, self.voice).stream() if c["type"] == "audio"])
                return await asyncio.to_thread(media.decode_pcm, mp3, media.CALL_RATE)
            except Exception as e:
                logger.warning("[phone] speech synthesis failed (%d): %s", attempt, e)
        return np.zeros(0, np.int16)

    # ------------------------------------------------------------------ audio in
    async def _listen(self, call: Call) -> None:
        while not call.ended.is_set():
            await asyncio.sleep(0.06)
            n = len(call.inbox) // 6 * 6            # 48 kHz -> 16 kHz takes 3 samples (6 bytes)
            if not n:
                continue
            raw = np.frombuffer(bytes(call.inbox[:n]), np.int16)
            del call.inbox[:n]
            call.got += len(raw)
            call.peak = max(call.peak, int(np.abs(raw.astype(np.int32)).max()))
            done = call.seg.feed(raw.reshape(-1, 3).mean(axis=1).astype(np.int16))
            if call.seg.draft is not None:
                draft, call.seg.draft = call.seg.draft, None
                call.drafting = self._spawn(self._recognise(call, draft))
            if call.seg.speaking:
                call.last = time.monotonic()
                if call.out and not call.guest and call.seg.voiced >= BARGE_IN * 50:       # the owner is really talking: stop and listen
                    call.out.clear()
                    call.turn += 1
            if done is not None:
                call.last = time.monotonic()
                call.hearing.put_nowait((done, call.drafting if call.seg.same else None))
                call.drafting = None

    async def _hear(self, call: Call) -> None:
        """One utterance at a time: two recognitions in parallel starve each other and finish out of order.
        Whatever piled up meanwhile is one thought, so it is recognised together."""
        while not call.ended.is_set():
            pcm, draft = await call.hearing.get()
            while not call.hearing.empty():
                pcm, draft = np.concatenate([pcm, call.hearing.get_nowait()[0]]), None
            t0, call.thinking, call.pending = time.monotonic(), True, pcm
            try:
                raw = await draft if draft is not None else await self._recognise(call, pcm)
                await self._heard(call, pcm, raw)
                call.pending = None
            finally:
                call.thinking = False
            logger.info("[phone] heard %.1f s of speech, level %d, recognised in %.1f s", len(pcm) / media.STT_RATE,
                        int(np.abs(pcm.astype(np.int32)).max()), time.monotonic() - t0)

    async def _recognise(self, call: Call, pcm: np.ndarray) -> str:
        peak = media.loudness(pcm)
        if peak < call.loud * 0.12:                 # somebody else in the room, the TV, our own echo
            return ""
        pcm = media.level(pcm)
        if not await asyncio.to_thread(media.has_speech, pcm):
            return ""
        if not call.guest and not call.vp_off:          # voiceprint (ADR-009): drop a clearly different voice in the room
            try:
                from . import speaker
                verdict, vsc = await asyncio.to_thread(speaker.verify, pcm)
            except Exception:
                verdict, vsc = "off", 0.0
            if verdict == "other":
                call.vp_drops += 1
                if call.vp_drops >= 3:                  # kept rejecting: a bad print must not deafen the owner
                    call.vp_off = True
                    logger.info("[phone] voiceprint kept rejecting (%.2f); trusting the line for the rest of the call", vsc)
                else:
                    logger.info("[phone] voice not the owner's (%.2f), ignored", vsc)
                    return ""
            elif verdict in ("owner", "unsure"):
                call.vp_drops = 0
        raw = await self._stt(pcm)
        if raw and raw != stt.UNCLEAR:
            call.loud = max(call.loud, min(peak, 8000))
            if peak > 2500 and not call.guest:
                self._level = call.loud
        return raw

    async def _heard(self, call: Call, pcm: np.ndarray, raw: str) -> None:
        if call.guest:
            text = "(tushunarsiz gap)" if raw == stt.UNCLEAR else human.clean_speech(raw.partition(" {yoki: ")[0])
            if text:
                call.notes.append(text)
                call.last = time.monotonic()
            return
        if raw == stt.UNCLEAR:                      # ask again ourselves: the agent would only invent a meaning
            now = time.monotonic()
            if (not call.ended.is_set() and not call.busy and not call.out and len(pcm) > media.STT_RATE
                    and media.loudness(pcm) > 1500 and now - call.sorry > 12):
                call.sorry = now
                self._spawn(self._speak(call, AGAIN, call.turn))
            return
        sure, _, maybe = raw.partition(" {yoki: ")
        text = human.clean_speech(sure)
        if not text or call.ended.is_set():
            return
        if human.is_greeting(text):                 # "allo?" needs a voice back at once, not a trip through the agent
            if not call.out and not call.speaking.locked():
                self._spawn(self._speak(call, STILL_HERE, call.turn))
            return
        if human.is_farewell(text):
            self.say(call.uid, "Xo'p, xayr.")
            call.closing = True
            await asyncio.sleep(2.5)
            await self.hang_up()
            return
        if self._tts == self._edge:
            self._spawn(self._connect_voice())      # reopen now if the server dropped an idle connection
        opening, call.opening = call.opening, ""
        call.busy, call.asked, call.last = True, False, time.monotonic()
        if call.waiting:
            call.waiting.cancel()
        call.waiting = self._spawn(self._fill(call))
        await self.on_speech(call.uid, f"{text} {{yoki: {maybe}" if maybe else text, opening)

    async def _local_stt(self, pcm: np.ndarray) -> str:
        try:
            return await asyncio.to_thread(stt.transcribe, pcm)
        except Exception as e:                      # Hermes internals moved: use its public, slower way
            logger.warning("[phone] fast recognition unavailable: %s: %s", type(e).__name__, e)
        from speech.transcription.transcriber import transcribe_audio

        def run() -> str:
            with tempfile.TemporaryDirectory(prefix="tgcall_") as d:
                r = transcribe_audio(media.write_wav(Path(d) / "gap.wav", pcm), source="voice_mode")
            if not r.get("success"):
                logger.warning("[phone] speech recognition failed: %s", r.get("error"))
            return r.get("transcript") or ""
        return await asyncio.to_thread(run)

    # ------------------------------------------------------------------ manners
    async def _fill(self, call: Call) -> None:
        """Silence on the phone feels like a dropped line, so say something while the agent works."""
        await asyncio.sleep(FILLER_AFTER)
        call.fillers += 1
        self._spawn(self._speak(call, FILLERS[call.fillers % len(FILLERS)], call.turn))
        while True:
            await asyncio.sleep(STILL_EVERY)
            self._spawn(self._speak(call, "Hali ishlayapman, kutib turing.", call.turn))

    async def _watch(self, call: Call) -> None:
        while not call.ended.is_set():
            await asyncio.sleep(1)
            now = time.monotonic()
            if now - call.started > MAX_CALL:
                await self.hang_up()
            elif call.busy or call.closing or call.out or call.guest:
                continue
            elif not call.asked and now - call.last > IDLE_ASK:
                self.say(call.uid, "Yana biror narsa kerakmi?")
                call.asked, call.last = True, now
            elif call.asked and now - call.last > IDLE_END:
                await self.hang_up()
