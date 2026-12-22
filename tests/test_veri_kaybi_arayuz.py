"""Arayuzde yazilanin ve cevabin sessizce kaybolmamasi (gercek Chrome)."""

from __future__ import annotations

import pytest
from arayuz import CHROME_YOK, arayuz  # noqa: F401 - fixture

pytestmark = CHROME_YOK
DUZENLE = "[...document.querySelectorAll('#mesajlar .mesaj.kullanici .geri-sar')].pop().click()"


@pytest.fixture
def a(arayuz):  # noqa: F811
    arayuz.proje("sohbet")
    return arayuz


def test_duzenle_kutu_bosaltilinca_iptal_olur(a):
    a.yaz("birinci")
    a.bekle(lambda: a.cevaplanan("birinci"))
    a.s.wait_for_timeout(500)
    a.s.evaluate(DUZENLE)
    assert a.s.input_value("#girdi") == "birinci"
    a.s.fill("#girdi", "")
    a.yaz("ilgisiz")
    a.bekle(lambda: a.cevaplanan("ilgisiz"))
    assert a.kullanici() == ["birinci", "ilgisiz"]
    # gercek duzenleme calismaya devam eder
    a.s.wait_for_timeout(500)
    a.s.evaluate(DUZENLE)
    a.yaz("duzeltilmis")
    a.bekle(lambda: a.cevaplanan("duzeltilmis"))
    assert a.kullanici() == ["birinci", "duzeltilmis"]


def test_akista_ayni_sohbete_tiklamak_cevabi_ve_sirayi_silmez(a):
    a.yaz("YAVAS soru")
    a.bekle(lambda: "CEVAP(['YAVAS soru" in a.ekran())
    a.yaz("siradaki")
    a.oturuma_tikla()
    a.s.type("#girdi", "yarim taslak")  # sira gonderilirken kutudaki taslak ezilmez
    a.bekle(lambda: a.cevaplanan("siradaki"))
    a.s.wait_for_timeout(500)
    assert a.kullanici() == ["YAVAS soru", "siradaki"]
    assert "CEVAP(['YAVAS soru" in a.ekran() and "CEVAP(['siradaki" in a.ekran()
    assert a.s.input_value("#girdi") == "yarim taslak"


def test_sohbet_acilamazsa_metin_kutuda_kalir(a):
    a.s.route(
        "**/api/oturumlar",
        lambda r: r.abort() if r.request.method == "POST" else r.continue_(),
    )
    a.yaz("uzun onemli mesaj")
    a.s.wait_for_timeout(800)
    assert a.s.input_value("#girdi") == "uzun onemli mesaj"


def _ajan_turlari(a) -> list[str]:
    return [k["metin"] for k in a.oturum().get("ajan_runlari", [])]


def test_silinen_ajan_turlari_geri_gelmez(arayuz):  # noqa: F811
    a = arayuz
    a.proje("onayli")
    for i, metin in enumerate(("ilk is", "ikinci is"), 1):
        a.yaz(metin)
        a.bekle(lambda i=i: len(_ajan_turlari(a)) == i)
        a.bekle(lambda: a.s.evaluate(
            "!document.querySelector('#btn-gonder').classList.contains('durdur')"))  # fmt: skip
        a.s.wait_for_timeout(500)
    a.oturuma_tikla()
    a.s.wait_for_timeout(800)
    a.s.evaluate(DUZENLE)
    a.s.wait_for_timeout(200)
    a.yaz("ikinci duzeltildi")
    a.bekle(lambda: "ikinci duzeltildi" in _ajan_turlari(a))
    a.s.wait_for_timeout(1500)
    assert _ajan_turlari(a) == ["ilk is", "ikinci duzeltildi"]
    a.bekle(lambda: a.s.evaluate(
        "!document.querySelector('#btn-gonder').classList.contains('durdur')"))  # fmt: skip
    a.yaz("/clear")
    a.s.wait_for_timeout(2000)
    assert _ajan_turlari(a) == []
    assert "ilk is" not in a.ekran()
