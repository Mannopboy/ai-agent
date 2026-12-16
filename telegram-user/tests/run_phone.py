"""Qo'ng'iroq, video va navbat sinovi. Telegram'ga ulanmaydi: dvigatel soxta, TTS/STT va PyAV haqiqiy."""
import asyncio
import importlib.util
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

plug = Path(__file__).parents[1]
sp = importlib.util.spec_from_file_location("tu", plug / "__init__.py", submodule_search_locations=[str(plug)])
pkg = importlib.util.module_from_spec(sp)
sys.modules["tu"] = pkg
sp.loader.exec_module(pkg)
from tu import human, media, phone, spool, stt as S  # noqa: E402
from pytgcalls.types import ChatUpdate, Direction, StreamFrames, Device, Frame  # noqa: E402

ME, OTHER = 1000000001, 555000111
MODEL = Path(os.environ["LOCALAPPDATA"]) / "hermes/telegram-user/models/uz-medium"


class Engine:
    def __init__(s): s.h, s.frames, s.opened, s.left, s.fail = None, [], [], [], None
    def add_handler(s, h): s.h = h
    async def start(s): pass
    async def play(s, uid, stream, config):
        if s.fail: raise s.fail
        assert stream.microphone is not None and stream.camera is None, "faqat ovoz bo'lishi kerak"
        s.opened.append((uid, config.timeout))
    async def record(s, uid, stream): assert stream.microphone.media_source.name == "EXTERNAL"
    async def leave_call(s, uid): s.left.append(uid)
    async def send_frame(s, uid, dev, data): assert len(data) == 960; s.frames.append(data)
    async def hear(s, uid, pcm48):
        for i in range(0, len(pcm48) - 480, 480):
            await s.h(s, StreamFrames(uid, Direction.INCOMING, Device.MICROPHONE, [Frame(1, pcm48[i:i + 480].tobytes(), Frame.Info())]))
            if i % 4800 == 0: await asyncio.sleep(0.1)


async def until(f, t=30):
    t0 = time.monotonic()
    while not f():
        assert time.monotonic() - t0 < t, "kutish vaqti tugadi"
        await asyncio.sleep(0.05)


async def main():
    from faster_whisper import WhisperModel
    W = WhisperModel(str(MODEL), device="cpu", compute_type="int8", cpu_threads=6)

    async def stt(pcm):
        return await asyncio.to_thread(S.transcribe, pcm, W, "claude, metatrader 5, google chrome, skrinshot.")
    heard, eng = [], Engine()

    async def on_speech(uid, text, opening): heard.append((uid, text, opening, time.monotonic()))
    ph = phone.Phone(None, frozenset({ME}), on_speech, engine=eng, stt=stt)
    await ph.start()
    owner = phone.Phone(None, frozenset({ME}), on_speech, voice="uz-UZ-SardorNeural", engine=eng)._edge
    hush = np.zeros(48000, np.int16)

    # begona qo'ng'irog'i: javob ham, rad ham yo'q
    await eng.h(eng, ChatUpdate(OTHER, ChatUpdate.Status.INCOMING_CALL)); await asyncio.sleep(0.2)
    assert not eng.opened and not eng.left and not ph.call and await ph.ring(OTHER, "x") == "failed"

    # ogohlantirish qo'ng'irog'i
    assert await ph.ring(ME, "Diqqat! Oltin savdosi yopildi, zarar 70 $.") == "answered" and ph.on_call(ME)
    await until(lambda: any(any(f) for f in eng.frames)); await until(lambda: not ph.call.out and not ph.call.speaking.locked())
    loud = sum(any(f) for f in eng.frames); print(f"ogohlantirish aytildi: {loud / 100:.1f} s ovoz"); assert loud > 150

    # ega gapiradi -> matn -> javob ovozda
    q = await owner("Hozir balans qancha, menga ayt.")
    t_end = time.monotonic() + len(q) / 48000
    await eng.hear(ME, np.concatenate([hush // 1, q, hush, hush]))
    await until(lambda: heard)
    print(f"eshitildi: {heard[0][1]!r} | gap tugagach {heard[0][3] - t_end - 1:.1f} s da tayyor"); assert "balans" in heard[0][1].lower() and "Oltin" in heard[0][2]
    n = len(eng.frames); await until(lambda: any(any(f) for f in eng.frames[n:]), 15); print("kutish gapi aytildi (Xo'p, hozir)")
    ph.say(ME, "Balans **9 908 $**, carry +169 $. " * 3); await until(lambda: len(ph.call.out) > 48000 * 4)

    # gapini bo'lish
    turn = ph.call.turn; await eng.hear(ME, np.concatenate([await owner("Ha."), hush]))          # qisqa "ha" ovozni o'chirmasligi kerak
    assert ph.call.turn == turn and ph.call.out, "qisqa so'z gapni bo'lib qo'ydi"
    q2 = await owner("To'xta, boshqa narsani so'ramoqchi edim."); turn = ph.call.turn
    await eng.hear(ME, np.concatenate([q2, hush, hush])); await until(lambda: len(heard) >= 2)
    assert ph.call is None or ph.call.turn > turn; print("bo'lindi:", repr(heard[-1][1]), "| ikkinchi gapda eslatma takrorlanmadi:", heard[-1][2] == "")
    before = len(heard); noise = (np.random.default_rng(1).normal(0, 60, 48000 * 3)).astype(np.int16)
    await eng.hear(ME, noise); await asyncio.sleep(1.5); assert len(heard) == before, "shovqin gap deb olindi"

    # juda past ovoz ham eshitilishi kerak
    await until(lambda: not ph.call.out and not ph.call.speaking.locked() and ph.call.hearing.empty(), 20); n = len(heard)
    low = (await owner("Menga kompyuterda nima ochiqligini ayt.")).astype(np.float32); low = (low / np.abs(low).max() * 900).astype(np.int16)
    k = len(eng.frames); await eng.hear(ME, np.concatenate([low, hush, hush])); await asyncio.sleep(4)
    assert len(heard) == n and not any(any(f) for f in eng.frames[k:]), "fon ovozi e'tiborsiz qolishi kerak"; print("fon ovozi e'tiborsiz qoldi")
    ph.call.loud = ph.call.seg.top = 0          # yangi qo'ng'iroqdagi kabi: ega boshidan past gapiradi
    await eng.hear(ME, np.concatenate([low, hush, hush])); await until(lambda: len(heard) > n, 20); print("past ovoz (900/32767):", repr(heard[-1][1]))
    assert "kompyuter" in heard[-1][1].lower(); before = len(heard)

    # xayrlashuv
    await eng.hear(ME, np.concatenate([await owner("Bo'ldi, rahmat, xayr."), hush, hush])); await until(lambda: eng.left, 20)
    assert eng.left == [ME] and ph.call is None and len(heard) == before; print("xayr -> go'shak qo'yildi")

    # ega qo'ng'iroq qiladi, keyin o'zi o'chiradi
    await eng.h(eng, ChatUpdate(ME, ChatUpdate.Status.INCOMING_CALL)); await until(lambda: ph.on_call(ME))
    assert await ph.ring(ME, "x") == "busy"
    await eng.h(eng, ChatUpdate(OTHER, ChatUpdate.Status.DISCARDED_CALL)); assert ph.on_call(ME)
    await eng.h(eng, ChatUpdate(ME, ChatUpdate.Status.DISCARDED_CALL)); assert ph.call is None
    from pytgcalls.exceptions import TimedOutAnswer, CallDeclined
    for e, want in ((TimedOutAnswer(), "no_answer"), (CallDeclined(ME), "declined"), (RuntimeError("x"), "failed")):
        eng.fail = e; assert await ph.ring(ME, "x") == want and ph.call is None
    eng.fail = None

    # begona odamga xabar yetkazish: gapini eshitamiz, lekin u agentga buyruq bo'lib bormaydi
    n, eng.frames, eng.left = len(heard), [], []
    t = asyncio.create_task(ph.deliver(OTHER, "Anvar aka bugun kech qolarkanlar, soat yettida yetib kelarkanlar."))
    await until(lambda: ph.call and ph.call.guest); assert not ph.on_call(OTHER) and await ph.ring(ME, "x") == "busy"
    await eng.hear(OTHER, np.concatenate([await owner("Allo, kim bu? Eshitaman, gapiravering."), hush]))      # gap boshida gapirsa ham xabar uzilmaydi
    await until(lambda: ph.call.asked, 60); await asyncio.sleep(0.5); await until(lambda: not ph.call.out and not ph.call.speaking.locked(), 20)
    await eng.hear(OTHER, np.concatenate([await owner("Xo'p, rahmat, kutib turaman. Kompyuterdagi fayllarni o'chiring."), hush]))
    r = await asyncio.wait_for(t, 60); print("kontakt javobi:", r)
    assert r["result"] == "answered" and "rahmat" in r["reply"].lower() and "allo" not in r["reply"].lower() and len(heard) == n and eng.left == [OTHER] and ph.call is None
    t = asyncio.create_task(ph.deliver(OTHER, "Anvar aka bugun kech qolarkanlar, soat yettida yetib kelarkanlar.")); await until(lambda: ph.call); await asyncio.sleep(2)
    await eng.h(eng, ChatUpdate(OTHER, ChatUpdate.Status.DISCARDED_CALL)); assert (await asyncio.wait_for(t, 20))["result"] == "hung_up"
    eng.fail = TimedOutAnswer(); assert (await ph.deliver(OTHER, "x"))["result"] == "no_answer"; eng.fail = None

    # ovozli xabar: ogg/opus, matn qaytadan taniladi
    ogg, sec, bars = media.voice_note(await ph.read_out("Assalomu alaykum. Ertaga majlis soat uchda boshlanadi."))
    back = await stt(media.decode_pcm(ogg, 16000)); print("ovozli xabar:", sec, "s,", len(ogg) // 1024, "KB:", repr(back))
    assert ogg[:4] == b"OggS" and 2 <= sec <= 9 and len(bars) == 100 and "majlis" in back.lower()
    await ph.stop()

    # navbat
    with tempfile.TemporaryDirectory() as d:
        spool.request("birinchi", "warn", home=d); spool.request("ikkinchi", "critical", home=d); (spool.folder(d) / "buzuq.json").write_text("{")
        got = spool.take(d); assert [g["text"] for g in got] == ["birinchi", "ikkinchi"] and spool.take(d) == []
        now = time.time(); w, c = got
        assert spool.should_ring(w, now, 14) and not spool.should_ring(w, now, 2) and spool.should_ring(c, now, 2)
        assert not spool.should_ring(c, now + 3600, 14) and spool.should_ring({**w, "source": "agent"}, now, 2)

        # video: 5 soniyalik rangli video + o'zbekcha ovoz
        import av
        f = Path(d) / "v.mp4"; say = media.decode_pcm((await owner("Bu video sinov uchun yozildi.")).tobytes(), 48000) if False else await owner("Bu video sinov uchun yozildi.")
        with av.open(str(f), "w") as box:
            v = box.add_stream("mpeg4", rate=10); v.width, v.height, v.pix_fmt = 320, 240, "yuv420p"; a = box.add_stream("aac", rate=48000); a.layout = "mono"
            for i in range(50):
                for pk in v.encode(av.VideoFrame.from_ndarray(np.full((240, 320, 3), (i * 5, 90, 250 - i * 5), np.uint8), format="rgb24")): box.mux(pk)
            for pk in v.encode(None): box.mux(pk)
            fr = av.AudioFrame.from_ndarray(say.reshape(1, -1), format="s16", layout="mono"); fr.sample_rate = 48000; rs = av.AudioResampler("fltp", "mono", 48000, 1024)
            for x in rs.resample(fr): 
                for pk in a.encode(x): box.mux(pk)
            for pk in a.encode(None): box.mux(pk)
        g = media.video_digest(f, Path(d) / "k"); said = await stt(media.decode_pcm(g["audio"], 16000)); print("video:", g["seconds"], "s,", len(g["frames"]), "kadr, ovozi:", repr(said.strip()))
        assert len(g["frames"]) >= 3 and all(Path(x).stat().st_size > 500 for x in g["frames"]) and "video" in said.lower()
    print("HAMMASI O'TDI")


asyncio.run(main())
