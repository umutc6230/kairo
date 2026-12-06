"""Evrensel hover mini bilgi kartlari arka uc uclari (/api/github/issue, /api/onizleme/*)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import uygulama_olustur
from app.routers.proje_ve_sistem import _html_meta_oku


@pytest.fixture
def istemci(tmp_path: Path):
    proje = tmp_path / "proje"
    proje.mkdir()
    (proje / "ornek.py").write_text(
        "\n".join(f"satir_{i} = {i}" for i in range(1, 15)), encoding="utf-8"
    )
    (proje / ".env").write_text("SECRET_KEY=gizli123\n", encoding="utf-8")
    alt = proje / "src"
    alt.mkdir()
    (alt / "a.js").write_text("console.log(1);\n", encoding="utf-8")

    app = uygulama_olustur(tmp_path / "veri")
    with TestClient(app, base_url="http://127.0.0.1") as c:
        baslik = {"X-YAS-Oturum": app.state.oturum_anahtari}
        c.post("/api/projeler", json={"yol": str(proje), "ad": "Test"}, headers=baslik)
        yield c, baslik, proje


def test_html_meta_oku():
    html = (
        "<html><head>"
        "<title>Baslik &amp; Test</title>"
        '<meta property="og:description" content="Kisa aciklama metni">'
        '<meta property="og:site_name" content="OrnekSite">'
        "</head><body>Merhaba</body></html>"
    )
    m = _html_meta_oku(html)
    assert m["baslik"] == "Baslik & Test"
    assert m["aciklama"] == "Kisa aciklama metni"
    assert m["site"] == "OrnekSite"


def test_onizleme_dosya_ve_satir_numarasi(istemci):
    c, baslik, proje = istemci
    r = c.get("/api/onizleme/dosya", params={"yol": "ornek.py:10"}, headers=baslik)
    assert r.status_code == 200
    d = r.json()
    assert d["tur"] == "dosya"
    assert d["ad"] == "ornek.py"
    assert d["uzanti"] == "PY"
    assert d["satir_sayisi"] == 14
    assert d["satir_hedef"] == 10
    assert "satir_10 = 10" in d["onizleme"]


def test_onizleme_klasor(istemci):
    c, baslik, _ = istemci
    r = c.get("/api/onizleme/dosya", params={"yol": "src"}, headers=baslik)
    assert r.status_code == 200
    d = r.json()
    assert d["tur"] == "klasor"
    assert d["ad"] == "src"
    assert d["oge_sayisi"] == 1


def test_onizleme_dosya_hassas_ve_kok_disi_engelli(istemci, tmp_path: Path):
    c, baslik, _ = istemci
    r_env = c.get("/api/onizleme/dosya", params={"yol": ".env"}, headers=baslik)
    assert r_env.status_code == 200
    assert "hata" in r_env.json()
    assert "gizli123" not in r_env.text

    dis = tmp_path / "dis.txt"
    dis.write_text("dis icerik", encoding="utf-8")
    r_dis = c.get("/api/onizleme/dosya", params={"yol": str(dis)}, headers=baslik)
    assert r_dis.status_code == 200
    assert "hata" in r_dis.json()
    assert "dis icerik" not in r_dis.text


def test_onizleme_link_ssrf_ve_ag_kapali(istemci):
    c, baslik, _ = istemci
    # Loopback / yerel hedef disari istek atmadan isaretlenir
    r_loc = c.get("/api/onizleme/link", params={"url": "http://127.0.0.1:8080/x"}, headers=baslik)
    assert r_loc.status_code == 200
    assert r_loc.json().get("yerel") is True

    # Ag kapaliyken disari cikmaz
    c.put("/api/ayarlar", json={"ag_acik": False}, headers=baslik)
    r_off = c.get(
        "/api/onizleme/link", params={"url": "https://example.com/dokuman"}, headers=baslik
    )
    assert r_off.status_code == 200
    assert r_off.json().get("ag_kapali") is True
    assert r_off.json()["host"] == "example.com"


def test_onizleme_link_html_parse(istemci):
    c, baslik, _ = istemci
    c.put("/api/ayarlar", json={"ag_acik": True}, headers=baslik)

    def _sahte_handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            content=b"<html><head><title>Kairo Docs</title>"
            b'<meta name="description" content="Desktop AI agent"></head></html>',
        )

    transport = httpx.MockTransport(_sahte_handler)
    gercek = httpx.AsyncClient

    def _mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return gercek(*args, **kwargs)

    with (
        patch("app.routers.proje_ve_sistem.yerel_hedef_mi", return_value=False),
        patch("app.routers.proje_ve_sistem.httpx.AsyncClient", side_effect=_mock_client),
    ):
        r = c.get("/api/onizleme/link", params={"url": "https://example.org/docs"}, headers=baslik)
    assert r.status_code == 200
    d = r.json()
    assert d["baslik"] == "Kairo Docs"
    assert d["aciklama"] == "Desktop AI agent"


def test_github_issue_ve_gecersiz_url(istemci):
    c, baslik, _ = istemci
    r_bad = c.get("/api/github/issue", params={"url": "https://evil.test/issues/1"}, headers=baslik)
    assert r_bad.status_code == 400

    sahte = json.dumps(
        {
            "number": 12,
            "title": "Hover onizleme destegi",
            "url": "https://github.com/umutc6230/kairo/issues/12",
            "state": "OPEN",
            "author": {"login": "umutc6230"},
            "createdAt": "2026-12-06T09:00:00Z",
            "labels": [{"name": "enhancement"}],
            "comments": [{"id": "1"}, {"id": "2"}],
        }
    )
    with patch("app.routers.proje_ve_sistem.sa.gh", return_value=(0, sahte)):
        r = c.get(
            "/api/github/issue",
            params={"url": "https://github.com/umutc6230/kairo/issues/12"},
            headers=baslik,
        )
    assert r.status_code == 200
    d = r.json()
    assert d["number"] == 12
    assert d["commentCount"] == 2
    assert "comments" not in d
