"""Canli RAM Yoneticisi servis ve API testleri."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.api import uygulama_olustur
from app.exceptions import UygulamaHatasi
from app.services import sistem

SAHTE_TASKLIST = (
    '"System","4","Services","0","256 K"\n'
    '"svchost.exe","800","Services","0","512.000 K"\n'
    '"Kairo.exe","999","Console","1","220.000 K"\n'
    '"llama-server.exe","1000","Console","1","4.200.000 K"\n'
    '"chrome.exe","2001","Console","1","1.048.576 K"\n'
    '"chrome.exe","2002","Console","1","524.288 K"\n'
    '"Discord.exe","3001","Console","1","409.600 K"\n'
    '"notepad.exe","4001","Console","1","12.000 K"\n'
)


def test_ram_kullanan_uygulamalar_gruplar_ve_korunanlari_eler():
    sahte = SimpleNamespace(returncode=0, stdout=SAHTE_TASKLIST)
    with (
        patch("app.services.sistem.sys.platform", "win32"),
        patch("app.services.sistem.subprocess.run", return_value=sahte),
    ):
        liste = sistem.ram_kullanan_uygulamalar(limit=8, min_mb=40)

    adlar = [u["ad"] for u in liste]
    # Sistem, Kairo, llama-server ve <40 MB notepad elenir
    assert adlar == ["chrome.exe", "Discord.exe"]
    assert liste[0]["gorunen_ad"] == "Google Chrome"
    assert liste[0]["surec_sayisi"] == 2
    assert liste[0]["ram_mb"] == 1536
    assert liste[1]["ram_mb"] == 400


@pytest.mark.parametrize(
    "yasak",
    [
        "svchost.exe",
        "explorer.exe",
        "Kairo.exe",
        "llama-server.exe",
        "python.exe",
        "../bad.exe",
        "",
    ],
)
def test_uygulama_kapat_korunan_ve_gecersiz_reddeder(yasak: str):
    with pytest.raises(UygulamaHatasi):
        sistem.uygulama_kapat(yasak)


def test_api_ram_uygulamalar_ve_kapat(tmp_path: Path):
    app = uygulama_olustur(tmp_path / "veri")
    with TestClient(app, base_url="http://127.0.0.1") as c:
        baslik = {"X-YAS-Oturum": app.state.oturum_anahtari}
        sahte_uyg = [
            {
                "ad": "chrome.exe",
                "gorunen_ad": "Google Chrome",
                "ram_mb": 2048,
                "ram_gb": 2.0,
                "surec_sayisi": 12,
            }
        ]
        with (
            patch("app.services.sistem.bellek", return_value={"bos_gb": 2.4, "toplam_gb": 16.0}),
            patch("app.services.sistem.ram_kullanan_uygulamalar", return_value=sahte_uyg),
        ):
            r = c.get("/api/sistem/ram-uygulamalar", headers=baslik)
            assert r.status_code == 200
            d = r.json()
            assert d["bellek"]["bos_gb"] == 2.4
            assert d["uygulamalar"][0]["ad"] == "chrome.exe"

        # Korunan surec API uzerinden de 400 doner
        r_yasak = c.post("/api/sistem/ram-kapat", json={"ad": "svchost.exe"}, headers=baslik)
        assert r_yasak.status_code == 400

        with (
            patch("app.services.sistem.uygulama_kapat", return_value=True),
            patch("app.services.sistem.bellek", return_value={"bos_gb": 6.8, "toplam_gb": 16.0}),
            patch("app.services.sistem.ram_kullanan_uygulamalar", return_value=[]),
        ):
            r_ok = c.post("/api/sistem/ram-kapat", json={"ad": "chrome.exe"}, headers=baslik)
            assert r_ok.status_code == 200
            assert r_ok.json()["kapatildi"] is True
            assert r_ok.json()["bellek"]["bos_gb"] == 6.8

        # Toplu kapatma (checkbox secimi): korunan varsa 400
        r_toplu_yasak = c.post(
            "/api/sistem/ram-kapat",
            json={"adlar": ["chrome.exe", "svchost.exe"]},
            headers=baslik,
        )
        assert r_toplu_yasak.status_code == 400

        with (
            patch(
                "app.services.sistem.uygulamalari_kapat",
                return_value={"kapatilanlar": ["chrome.exe", "Discord.exe"], "basarisizlar": []},
            ),
            patch("app.services.sistem.bellek", return_value={"bos_gb": 7.5, "toplam_gb": 16.0}),
            patch("app.services.sistem.ram_kullanan_uygulamalar", return_value=[]),
        ):
            r_toplu = c.post(
                "/api/sistem/ram-kapat",
                json={"adlar": ["chrome.exe", "Discord.exe"]},
                headers=baslik,
            )
            assert r_toplu.status_code == 200
            veri = r_toplu.json()
            assert veri["kapatildi"] is True
            assert veri["kapatilanlar"] == ["chrome.exe", "Discord.exe"]
            assert veri["basarisizlar"] == []
            assert veri["bellek"]["bos_gb"] == 7.5


def test_uygulamalari_kapat_tekil_ve_korunan_kontrolu():
    with pytest.raises(UygulamaHatasi):
        sistem.uygulamalari_kapat([])
    with pytest.raises(UygulamaHatasi):
        sistem.uygulamalari_kapat(["chrome.exe", "Kairo.exe"])

    sahte_ok = SimpleNamespace(returncode=0)
    sahte_hata = SimpleNamespace(returncode=1)
    with (
        patch("app.services.sistem.sys.platform", "win32"),
        patch("app.services.sistem.subprocess.run", side_effect=[sahte_ok, sahte_hata]),
        patch("app.services.sistem.time.sleep"),
    ):
        sonuc = sistem.uygulamalari_kapat(["chrome.exe", "CHROME.exe", "Discord.exe"])
    assert sonuc == {"kapatilanlar": ["chrome.exe"], "basarisizlar": ["Discord.exe"]}
