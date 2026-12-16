"""Haqiqiy ntgcalls dvigatelining ikki nusxasi shu kompyuterda bir-biriga qo'ng'iroq qiladi (Telegram'siz).
Ega tomonda REAL eshitiladigan ovoz o'lchanadi: qachon boshlandi, uzilish bormi, matni to'g'rimi."""
import asyncio, importlib.util, os, sys, tempfile, time
from pathlib import Path
import numpy as np
plug = Path(__file__).parents[1]
sp = importlib.util.spec_from_file_location("tu", plug / "__init__.py", submodule_search_locations=[str(plug)])
pkg = importlib.util.module_from_spec(sp); sys.modules["tu"] = pkg; sp.loader.exec_module(pkg)
from tu import media, phone, stt as S
from ntgcalls import NTgCalls, DhConfig, StreamMode, StreamDevice, FrameData, MediaDescription, AudioDescription, MediaSource, VideoRotation
from pytgcalls.methods.utilities.stream_params import StreamParams
from pytgcalls.types import ChatUpdate, StreamFrames, Direction, Device, Frame
ME, BOT = 1000000001, 777111222
PRIME = bytes.fromhex("c71caeb9c6b1c9048e6c522f70f13f73980d40238e3e21c14934d037563d930f48198a0aa7c14058229493d22530f4dbfa336f6e0ac925139543aed44cce7c3720fd51f69458705ac68cd4fe6b6b13abdc9746512969328454f18faf8c595f642477fe96bb2a941d5bcd1d4ac8cc49880708fa9b378e3c4f3a9060bee67cf9a4a4a695811051907e162753b56b0f6b410dba74d8a84b2a14b3144e0ef1284754fd17ed950d5965b4b9dd46582db1178d169c6bc465b0d6ff9ca3928fef5b9ae4e418fc15e83ebea0f87fa9ff5eed70050ded2849f47bf959d956850ce929851f0d8115f635b105ee2e4e15d04b2454bf6f4fadf034b10403119cd8e3b92fcc5b")


class Wire:
    """Hermes tomoni uchun PyTgCalls o'rnini bosadi, ichida haqiqiy NTgCalls; narigi uchida 'ega' turadi."""
    def __init__(s): s.a, s.b, s.h, s.heard, s.left = NTgCalls(), NTgCalls(), None, [], asyncio.Event()
    def add_handler(s, h): s.h = h
    async def start(s):
        L = asyncio.get_running_loop(); run = lambda c: asyncio.run_coroutine_threadsafe(c, L)
        async def sig(x, uid, d):
            try: await x.send_signaling_data(uid, d)
            except Exception: pass
        s.a.on_signaling_data(lambda c, d: run(sig(s.b, BOT, d))); s.b.on_signaling_data(lambda c, d: run(sig(s.a, ME, d)))
        async def fa(fr): await s.h(s, StreamFrames(ME, Direction.INCOMING, Device.MICROPHONE, [Frame(x.ssrc, x.data, Frame.Info()) for x in fr]))
        def fb(c, m, d, fr):
            t = time.monotonic(); s.heard.extend((t, x.data) for x in fr)
        s.a.on_frames(lambda c, m, d, fr: run(fa(fr))); s.b.on_frames(fb)
        s.up = {"a": asyncio.Event(), "b": asyncio.Event()}
        for k, x in (("a", s.a), ("b", s.b)): x.on_connection_change(lambda c, st, k=k: "CONNECTED" in str(st.state) and L.call_soon_threadsafe(s.up[k].set))
    async def play(s, uid, stream, config):
        dh = lambda: DhConfig(3, PRIME, os.urandom(256)); ext = lambda: AudioDescription(MediaSource.EXTERNAL, 48000, 1, "", False)
        desc = await StreamParams.get_stream_params(stream)
        await s.a.create_p2p_call(ME); await s.a.set_stream_sources(ME, StreamMode.CAPTURE, desc)
        await s.b.create_p2p_call(BOT); await s.b.set_stream_sources(BOT, StreamMode.CAPTURE, MediaDescription(ext(), None, None, None))
        await s.b.set_stream_sources(BOT, StreamMode.PLAYBACK, MediaDescription(ext(), None, None, None))
        ha = await s.a.init_exchange(ME, dh(), None); gb = await s.b.init_exchange(BOT, dh(), ha)
        pa = await s.a.exchange_keys(ME, gb, 0); await s.b.exchange_keys(BOT, pa.g_a_or_b, pa.key_fingerprint)
        v = NTgCalls.get_protocol().library_versions
        await asyncio.gather(s.a.connect_p2p(ME, [], v, True, None), s.b.connect_p2p(BOT, [], v, True, None))
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in s.up.values())), 15); s.t0 = time.monotonic()
    async def record(s, uid, stream): await s.a.set_stream_sources(uid, StreamMode.PLAYBACK, await StreamParams.get_record_params(stream))
    async def send_frame(s, uid, dev, data): await s.a.send_external_frame(uid, Device.to_raw(dev), data, FrameData(0, VideoRotation.VIDEO_ROTATION_0, 0, 0))
    async def leave_call(s, uid):
        for x, u in ((s.a, ME), (s.b, BOT)):
            try: await x.stop(u)
            except Exception: pass
        s.left.set()
    async def owner_says(s, pcm):
        t = time.monotonic()
        for i in range(0, len(pcm) - 479, 480):
            await s.b.send_external_frame(BOT, StreamDevice.MICROPHONE, pcm[i:i + 480].tobytes(), FrameData(0, VideoRotation.VIDEO_ROTATION_0, 0, 0))
            while time.monotonic() - t < i / 48000 - 0.03: await asyncio.sleep(0.005)
    def report(s):
        x = np.frombuffer(b"".join(d for _, d in s.heard), np.int16)
        first = next((t - s.t0 for t, d in s.heard if np.abs(np.frombuffer(d, np.int16).astype(int)).max() > 500), None)
        return x, first


def model():
    from faster_whisper import WhisperModel
    return WhisperModel(str(Path(os.environ["LOCALAPPDATA"]) / "hermes/telegram-user/models/uz-medium"), device="cpu", compute_type="int8", cpu_threads=6)


async def main():
    box = {}
    def tr(pcm):
        if "m" not in box: box["m"] = model()          # jonli tizimdagi kabi: birinchi gapda yuklanadi
        return S.transcribe(pcm, box["m"])
    async def stt(pcm): return await asyncio.to_thread(tr, pcm)
    w, heard = Wire(), []
    async def on_speech(uid, text, opening): heard.append(text)
    kw = {"warm": (lambda: asyncio.to_thread(lambda: box.setdefault("m", model())))} if "warm" in phone.Phone.__init__.__code__.co_varnames else {}
    ph = phone.Phone(None, frozenset({ME}), on_speech, engine=w, stt=stt, **kw); await ph.start()
    allo = await phone.Phone(None, frozenset({ME}), on_speech, voice="uz-UZ-SardorNeural", engine=w)._edge("Allo. Allo?")
    TEXT = "Salom! Bu Hermes. Sinov uchun qo'ng'iroq qilyapman."
    async def owner():
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in w.up.values())), 20); await asyncio.sleep(0.15); await w.owner_says(allo)
    o = asyncio.create_task(owner()); print("natija:", await ph.ring(ME, TEXT)); await o; await asyncio.sleep(9)
    x, first = w.report(); print(f"egaga kelgan kadrlar: {len(w.heard)}, jami {len(x) / 48000:.1f} s, eng baland {np.abs(x.astype(int)).max() if len(x) else 0}"); print("ovoz boshlandi (ko'targandan keyin):", f"{first:.1f} s" if first is not None else "ESHITILMADI")
    said = await stt(np.concatenate([x[:len(x) // 3 * 3].reshape(-1, 3).mean(1).astype(np.int16)])) if first is not None else ""
    print("ega eshitgan gap:", repr(said)); print("agentga o'tgan gaplar:", heard)
    # JAVOB tezligi: ega gapini tugatgandan agentga yetguncha va javob matnidan birinchi ovozgacha
    q = await phone.Phone(None, frozenset({ME}), on_speech, voice="uz-UZ-SardorNeural", engine=w)._edge("Google Chromeni yoping."); q = q[:np.flatnonzero(np.abs(q) > 400)[-1]]
    stamp = []
    async def timed(uid, text, opening):
        stamp.append((time.monotonic(), text)); k = len(w.heard); t = time.monotonic(); ph.say(ME, "Google Chrome yopildi. Yana nima qilib beray?")
        while not any(np.abs(np.frombuffer(d, np.int16).astype(int)).max() > 500 for _, d in w.heard[k:]): await asyncio.sleep(0.02)
        stamp.append((time.monotonic() - t, ""))
    ph.on_speech = timed; await w.owner_says(q); t_end = time.monotonic(); await w.owner_says(np.zeros(48000 * 2, np.int16))
    while len(stamp) < 2 and time.monotonic() - t_end < 25: await asyncio.sleep(0.05)
    print(f"JAVOB: gap tugagach agentga {stamp[0][0] - t_end:.1f} s ({stamp[0][1]!r}); matndan ovozgacha {stamp[1][0]:.1f} s", flush=True)
    await ph.hang_up(); ok = first is not None and first < 0.6 and "hermes" in said.lower() and "qilyapman" in said.lower() and not heard
    print("O'TDI" if ok else "YIQILDI", flush=True); os._exit(0 if ok else 1)
asyncio.run(main())
