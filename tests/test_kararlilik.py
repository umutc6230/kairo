"""Harcama kaydı, yerel yedekler ve RAM kapatma akışları."""

import subprocess
from unittest.mock import patch

import pytest

from app.agent.runner import Run, RunDeposu
from app.exceptions import UygulamaHatasi
from app.services import sistem
from app.services.ayarlar import KullaniciAyarlari
from app.services.oturumlar import Mesaj, OturumDeposu
from app.services.yedek import Yedekler
from app.services.yonlendirici import gunluk_maliyet_usd, maliyet_analitigi, model_sec


def test_kopya_silme_ve_yedek_harcamayi_degistirmez(tmp_path):
    kayit = OturumDeposu(tmp_path)
    r = RunDeposu(tmp_path)
    ayar = KullaniciAyarlari(gunluk_butce_usd=1)
    o = kayit.olustur()
    o.mesajlar.append(
        Mesaj(rol="asistan", model="a/b", metin="ozel", istatistik={"maliyet_usd": 1.2})
    )
    kayit.kaydet(o)
    y = Yedekler(kayit)
    y.olustur(True)
    y.olustur(True)
    assert len(y.liste()) == 1
    c = kayit.catal(o.id)
    assert gunluk_maliyet_usd(r, kayit) == 1.2
    kayit.sil(o.id)
    kayit.sil(c.id)
    assert gunluk_maliyet_usd(r, kayit) == 1.2
    assert y.isle(y.liste()[0]) == 1
    assert kayit.liste()[0]["id"] != o.id
    assert gunluk_maliyet_usd(RunDeposu(tmp_path), kayit) == 1.2
    panel = maliyet_analitigi(r, ayar)
    assert panel["bugun_usd"] == 1.2 and panel["butce_asildi"]
    assert model_sec("a/b", ayar, None, panel["bugun_usd"])[0] == ayar.model
    assert b"ozel" not in r.harcamalar.yol.read_bytes()
    with pytest.raises(UygulamaHatasi):
        y.isle("../x")


def test_eski_dosyalari_bir_kez_aktar(tmp_path):
    o = OturumDeposu(tmp_path)
    s = o.olustur()
    s.mesajlar.append(Mesaj(rol="asistan", istatistik={"maliyet_usd": 0.4}))
    o.kaydet(s)
    o.catal(s.id)
    r = RunDeposu(tmp_path)
    ana = Run(hedef="ana")
    alt = Run(hedef="alt", parent=ana.id)
    for run in (ana, alt):
        run.kullanim.maliyet_usd = 0.2
        r.kaydet(run)
    r.harcamalar.yol.unlink()
    for _ in range(2):
        assert gunluk_maliyet_usd(RunDeposu(tmp_path), OturumDeposu(tmp_path)) == 0.6


def test_normal_kapat_ve_zaman_asimi():
    with (
        patch.object(sistem.sys, "platform", "win32"),
        patch.object(
            sistem.subprocess, "run", side_effect=subprocess.TimeoutExpired("taskkill", 8)
        ) as komut,
    ):
        assert not sistem.uygulama_kapat("chrome.exe")
        assert "/F" not in komut.call_args.args[0]
        sistem.uygulamalari_kapat(["chrome.exe"], zorla=True)
        assert "/F" in komut.call_args.args[0] and "/T" not in komut.call_args.args[0]


async def test_koruma_ve_yedek_api(istemci):
    assert "model" in (await istemci.get("/api/koruma")).json()
    await istemci.post("/api/oturumlar")
    yol = "/api/sohbet-yedekleri"
    for _ in range(8):
        adlar = (await istemci.post(yol)).json()["yedekler"]
    assert len(adlar) == 7
    sec = yol + "/" + adlar[0]
    assert (await istemci.post(sec)).json()["adet"] >= 1
    assert len((await istemci.delete(sec)).json()) == 6


def test_tekrar_ayri_harcama(tmp_path):
    r = RunDeposu(tmp_path)
    run = Run(hedef="deneme")
    run.kullanim.maliyet_usd = 0.4
    r.kaydet(run)
    run.deneme += 1
    run.kullanim.maliyet_usd = 0.1
    r.kaydet(run)
    r.kaydet(run)
    assert gunluk_maliyet_usd(r) == 0.5


def test_liste_onbellek_ve_arama(tmp_path):
    depo = OturumDeposu(tmp_path)
    o = depo.olustur()
    depo.liste()
    with patch("app.services.oturumlar.json_oku", side_effect=AssertionError):
        assert depo.liste()[0]["mesaj_sayisi"] == 0
    o.mesajlar.append(Mesaj(rol="kullanici", metin="merhaba"))
    depo.kaydet(o)
    assert depo.liste()[0]["mesaj_sayisi"] == 1
    assert depo.liste("merhaba") and not depo.liste("yok")


async def test_ucretli_arac_kayitlari():
    from app.services.sohbet import arac_calistir

    for ad in ["video_uret", "gorsel_uret", "cli_ye_yaptir", "hesapla"]:
        _, kayit = await arac_calistir(
            {"id": "c1", "function": {"name": ad, "arguments": "{}"}},
            {ad: lambda: {"maliyet_usd": 0.125}},
            lambda _: None,
            {},
        )
        assert kayit.get("maliyet_usd") == (None if ad == "hesapla" else 0.125)
