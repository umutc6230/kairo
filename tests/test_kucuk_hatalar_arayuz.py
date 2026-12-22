"""P2/P3 arayuz hatalari (gercek tarayici)."""

from __future__ import annotations

import json
import sys

from arayuz import CHROME_YOK, arayuz  # noqa: F401 - fixture

pytestmark = CHROME_YOK


def test_claude_izin_penceresi_esc_ile_kaybolmaz(arayuz) -> None:  # noqa: F811
    onay = {"id": "o1", "arac": "cc:Bash", "yan_etki": "komut", "ozet": "rm x", "karar": "bekliyor"}
    arayuz.s.route("**/api/onaylar", lambda r: r.fulfill(json={"onaylar": [onay]}))
    pencere = arayuz.s.locator(".modal", has_text="Claude Code izin istiyor")
    pencere.wait_for(timeout=15000)
    arayuz.s.keyboard.press("Escape")
    pencere.wait_for(state="detached")
    pencere.wait_for(timeout=15000)  # karar verilmedi: yeniden sorulur
    assert pencere.count() == 1


def test_disa_aktar_masaustunde_kaydet_penceresini_kullanir(arayuz) -> None:  # noqa: F811
    arayuz.proje("sohbet")
    arayuz.yaz("merhaba")
    arayuz.bekle(lambda: arayuz.cevaplanan("merhaba"))
    arayuz.s.evaluate(
        "window.pywebview = {api: {dosya_kaydet: async (ad, m) => {"
        " (window.__kayit ||= []).push([ad, m]); return ad; }}}"
    )
    arayuz.yaz("/export")
    arayuz.bekle(lambda: arayuz.s.evaluate("(window.__kayit || []).length") == 1)
    ad, metin = arayuz.s.evaluate("window.__kayit[0]")
    assert ad.endswith(".md") and "merhaba" in metin


def test_terminal_uzun_ciktidan_sonra_yeni_satiri_gosterir(arayuz) -> None:  # noqa: F811
    arayuz.proje("onayli")
    betik = arayuz.tmp / "proje" / "uzun.py"
    betik.write_text(
        "import time\n"
        "for i in range(3000): print('satir', i, 'x' * 20, flush=True)\n"
        "time.sleep(2)\nprint('SON-SATIR', flush=True)\n",
        encoding="utf-8",
    )
    arayuz.s.click('[data-dock="terminal"]')
    arayuz.s.fill("#tm-girdi", f'"{sys.executable}" uzun.py')
    arayuz.s.press("#tm-girdi", "Enter")
    arayuz.bekle(lambda: "[bitti" in arayuz.s.inner_text("#tm-cikti"))
    son = arayuz.s.inner_text("#tm-cikti").splitlines()[-4:]
    assert "SON-SATIR" in son and sum("SON-SATIR" in x for x in son) == 1


def test_karisik_sohbette_sira_zamana_gore(arayuz) -> None:  # noqa: F811
    oid = arayuz.api.post("/api/oturumlar").json()["id"]
    yol = arayuz.tmp / "veri" / "oturumlar" / f"{oid}.json"
    o = json.loads(yol.read_text(encoding="utf-8"))
    saat = ["10:00", "10:01", "12:00", "12:01"]
    metin = ["ILK SORU", "ILK CEVAP", "SON SORU", "SON CEVAP"]
    o["baslik"] = "karisik"
    o["mesajlar"] = [
        {"id": f"m{i}", "rol": ("kullanici", "asistan")[i % 2], "metin": m,
         "zaman": f"2026-12-01T{saat[i]}:00"} for i, m in enumerate(metin)
    ]  # fmt: skip
    o["ajan_runlari"] = [{"run": "yok", "metin": "AJAN ISI", "zaman": "2026-12-01T11:00:00"}]
    yol.write_text(json.dumps(o), encoding="utf-8")
    arayuz.yenile()
    arayuz.s.click(f'.oturum[data-id="{oid}"]')
    beklenen = ("ILK SORU", "ILK CEVAP", "AJAN ISI", "SON SORU", "SON CEVAP")
    arayuz.bekle(
        lambda: all(x in arayuz.ekran() for x in beklenen)
    )  # cevap metni sonraki karede cizilir
    e = arayuz.ekran()
    sira = [e.index(x) for x in beklenen]
    assert sira == sorted(sira)


def test_ajan_turunun_zamani_saklanir(tmp_path) -> None:
    from app.services.oturumlar import OturumDeposu

    d = OturumDeposu(tmp_path)
    o = d.ajan_run_ekle(d.olustur().id, "r1", "is")
    assert o.ajan_runlari[0]["zaman"][:2] == "20"


def test_bitenler_yenilenince_kapanmaz(arayuz) -> None:  # noqa: F811
    is_ = {"id": "i1", "asama": "bitti", "baslik": "x", "proje_kok": "C:/p", "runlar": []}
    arayuz.s.route("**/api/superajan", lambda r: r.fulfill(json={"isler": [is_]}))
    ciz = "import('/web/superajan.js').then(m => m.isEmirleriCiz())"
    arayuz.s.evaluate(ciz)
    arayuz.s.evaluate("document.querySelector('#aj-isler-liste details').open = true")
    arayuz.s.evaluate(ciz)
    assert arayuz.s.evaluate("document.querySelector('#aj-isler-liste details').open")


def test_numarali_liste_kod_blogundan_sonra_surer(arayuz) -> None:  # noqa: F811
    def md(metin: str) -> str:
        return arayuz.s.evaluate("m => import('/web/md.js').then(x => x.md(m))", metin)

    kodlu = md("1. bir\n```sh\nls\n```\n2. iki\n```sh\ncd\n```\n3. uc")
    assert '<ol start="2"><li>iki' in kodlu and '<ol start="3"><li>uc' in kodlu
    assert md("1. bir\n\n2. iki\n\n3. uc").count("<ol") == 1
    assert md("- a\n\nparagraf\n\n- b").count("<ul") == 2


def test_port_acilislar_arasinda_ayni_kalir(tmp_path) -> None:
    import socket

    from app.main import kalici_port

    ilk = kalici_port(tmp_path)
    assert kalici_port(tmp_path) == ilk
    with socket.socket() as s:  # baska program tutuyorsa acilis bozulmaz
        s.bind(("127.0.0.1", ilk))
        s.listen()
        assert kalici_port(tmp_path) != ilk
