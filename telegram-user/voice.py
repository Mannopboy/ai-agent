"""Edge speech over one connection kept open for the whole call.

``edge_tts`` opens a new connection for every sentence, which costs 1.5 s of the 2 s before the first sound."""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger(__name__)


class Line:
    def __init__(self, voice: str):
        self.voice, self._http, self._ws, self._lock = voice, None, None, asyncio.Lock()

    async def open(self) -> None:
        async with self._lock:
            await self._connect()

    async def _connect(self) -> None:
        if self._ws is not None and not self._ws.closed:
            return
        await self._drop()
        import aiohttp
        from edge_tts import communicate as e
        self._http = aiohttp.ClientSession(trust_env=True, timeout=aiohttp.ClientTimeout(total=None, sock_connect=8))
        self._ws = await self._http.ws_connect(
            f"{e.WSS_URL}&ConnectionId={e.connect_id()}&Sec-MS-GEC={e.DRM.generate_sec_ms_gec()}&Sec-MS-GEC-Version={e.SEC_MS_GEC_VERSION}",
            compress=15, headers=e.DRM.headers_with_muid(e.WSS_HEADERS), ssl=e._SSL_CTX)
        await self._ws.send_str(
            f"X-Timestamp:{e.date_to_string()}\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n"
            '{"context":{"synthesis":{"audio":{"metadataoptions":{"sentenceBoundaryEnabled":"false","wordBoundaryEnabled":"false"},'
            '"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}\r\n')

    async def _drop(self) -> None:
        ws, http, self._ws, self._http = self._ws, self._http, None, None
        for x in (ws, http):
            try:
                if x is not None:
                    await x.close()
            except Exception:
                logger.debug("[voice] close failed", exc_info=True)

    async def close(self) -> None:
        async with self._lock:
            await self._drop()

    async def mp3(self, text: str):
        """Yield MP3 chunks. An idle connection may have been closed by the server: retried once if nothing came yet."""
        import aiohttp
        from edge_tts import communicate as e
        from xml.sax.saxutils import escape
        async with self._lock:
            for attempt in (1, 2):
                got = finished = False
                try:
                    await self._connect()
                    cfg = e.TTSConfig(self.voice, "+0%", "+0%", "+0Hz", "SentenceBoundary")
                    await self._ws.send_str(e.ssml_headers_plus_data(e.connect_id(), e.date_to_string(), e.mkssml(cfg, escape(text))))
                    while True:
                        m = await asyncio.wait_for(self._ws.receive(), 8)
                        if m.type == aiohttp.WSMsgType.BINARY:
                            n = int.from_bytes(m.data[:2], "big")
                            if b"Path:audio" in m.data[:n + 2] and len(m.data) > n + 2:
                                got = True
                                yield m.data[n + 2:]
                        elif m.type == aiohttp.WSMsgType.TEXT:
                            if "Path:turn.end" in m.data:
                                finished = True
                                return
                        else:
                            raise ConnectionError(f"speech connection: {m.type.name}")
                except Exception:
                    if got or attempt == 2:
                        raise
                finally:
                    if not finished:            # also when the listener stopped half-way: leftovers must not leak into the next sentence
                        await self._drop()
