"""Arayuz testleri icin ortak duzen: gercek sunucu + sahte llama-server + kurulu Chrome."""

from __future__ import annotations

import json
import shutil
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from app.agent import tarayici as tr

CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
CHROME_YOK = pytest.mark.skipif(
    not tr.playwright_var() or not (CHROME.exists() or shutil.which("chrome")),
    reason="Playwright ya da Chrome yok",
)
HAZIR = "document.documentElement.dataset.hazir === '1'"


def bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class SahteModel(BaseHTTPRequestHandler):
    """Son kullanici mesajini "CEVAP(...)" olarak akitir; mesajda YAVAS gecerse yavas akar."""

    def _json(self, veri: dict) -> None:
        govde = json.dumps(veri).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self) -> None:  # noqa: N802
        self._json({"status": "ok", "data": [{"id": "deepseek-heretic"}]})

    def do_POST(self) -> None:  # noqa: N802
        g = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("/tokenize"):
            return self._json({"tokens": [0] * (len(g.get("content", "")) // 3)})
        son = str([m["content"] for m in g["messages"] if m["role"] == "user"][-1:])
        yavas = "YAVAS" in son
        cevap = f"CEVAP({son[-60:]}) " + "k " * (30 if yavas else 2)
        if not g.get("stream"):
            mesaj = {"role": "assistant", "content": cevap}
            return self._json({"choices": [{"message": mesaj, "finish_reason": "stop"}]})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        try:
            for w in cevap.split(" "):
                parca = json.dumps({"choices": [{"delta": {"content": w + " "}}]})
                self.wfile.write(f"data: {parca}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.1 if yavas else 0)
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError:
            pass

    def log_message(self, *_a) -> None:
        pass


class Ortam:
    """Acik sayfa + API istemcisi + sik kullanilan arayuz adimlari."""

    def __init__(self, sayfa, api: httpx.Client, tmp: Path) -> None:
        self.s, self.api, self.tmp = sayfa, api, tmp

    def proje(self, mod: str, guven: str = "guvenilir") -> str:
        yol = self.tmp / "proje"
        yol.mkdir(exist_ok=True)
        pid = self.api.post("/api/projeler", json={"yol": str(yol), "guven": guven}).json()["id"]
        assert self.api.put(f"/api/projeler/{pid}/mod", json={"mod": mod}).status_code == 200
        self.yenile()
        return pid

    def yenile(self) -> None:
        self.s.reload()
        self.s.wait_for_function(HAZIR, timeout=60000)

    def yaz(self, metin: str) -> None:
        self.s.fill("#girdi", metin)
        self.s.press("#girdi", "Escape")  # komut onerisi aciksa kapanir
        self.s.press("#girdi", "Enter")

    def bekle(self, kosul, sn: float = 30) -> None:
        son = time.monotonic() + sn
        while not kosul():
            assert time.monotonic() < son, "zaman asimi"
            self.s.wait_for_timeout(100)

    def oturum(self) -> dict:
        oid = self.s.evaluate("import('/web/ortak.js').then(m => m.durum.oturumId)")
        return self.api.get(f"/api/oturumlar/{oid}").json() if oid else {}

    def kullanici(self) -> list[str]:
        """Sunucudaki kullanici mesajlari."""
        return [m["metin"] for m in self.oturum().get("mesajlar", []) if m["rol"] == "kullanici"]

    def cevaplanan(self, metin: str) -> bool:
        return any(
            m["rol"] == "asistan" and f"CEVAP(['{metin}" in m["metin"]
            for m in self.oturum().get("mesajlar", [])
        )

    def ekran(self) -> str:
        return self.s.inner_text("#mesajlar")

    def oturuma_tikla(self) -> None:
        self.s.click(f'.oturum[data-id="{self.oturum()["id"]}"]')


@pytest.fixture
def arayuz(tmp_path, monkeypatch):
    import uvicorn
    from playwright.sync_api import sync_playwright

    from app.api import uygulama_olustur

    model = ThreadingHTTPServer(("127.0.0.1", 0), SahteModel)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    veri = tmp_path / "veri"
    veri.mkdir()
    (veri / "ayarlar.json").write_text(json.dumps({
        "adres": f"http://127.0.0.1:{model.server_port}", "otomatik_baslat": False,
        "sunucu_acik": False, "llm_dizin": str(tmp_path), "model": "deepseek-heretic",
        "saglayici": "yerel", "dil": "tr"}), encoding="utf-8")  # fmt: skip
    app = uygulama_olustur(veri, gecit=False)
    port = bos_port()
    sunucu = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error", log_config=None)
    )
    is_ = threading.Thread(target=sunucu.run, daemon=True)
    is_.start()
    while not sunucu.started:
        time.sleep(0.05)
    adres = f"http://127.0.0.1:{port}"
    baslik = {"X-YAS-Oturum": app.state.oturum_anahtari}
    with sync_playwright() as p, httpx.Client(base_url=adres, headers=baslik, timeout=60) as api:
        yol = str(CHROME) if CHROME.exists() else shutil.which("chrome")
        b = p.chromium.launch(executable_path=yol)
        s = b.new_page(viewport={"width": 1280, "height": 800})
        hatalar: list[str] = []
        s.on("pageerror", lambda e: hatalar.append(str(e)))
        s.goto(adres)
        s.wait_for_function(HAZIR, timeout=60000)
        yield Ortam(s, api, tmp_path)
        b.close()
    sunucu.should_exit = True
    is_.join(15)
    model.shutdown()
    assert hatalar == []
