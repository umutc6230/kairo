"""P2/P3 arka uc hatalari: is akisi, hafiza, ajan listesi, LSP, ek kodlamasi, terminal, arama."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest
from test_a3_ajan import SahteModel, bitir, kur, proje  # noqa: F401 - fixture

from app.agent.akis import Akis, AkisDeposu, calistir
from app.agent.runner import Run, RunDeposu, RunDurum, olay_akisi
from app.exceptions import UygulamaHatasi


# ------------------------------------------------------------ is akisi
async def test_akis_onay_bekleyen_ajanda_durur_ve_ayni_gorevle_surer(tmp_path: Path) -> None:
    cagrilar: list[tuple[str, str]] = []

    async def ajan(hedef: str, run_id: str = ""):
        cagrilar.append((hedef, run_id))
        return ("basarili" if run_id else "onay_bekliyor"), "x", "r1"

    a = Akis(ad="t", adimlar=[
        {"id": "a", "tur": "ajan", "hedef": "yap"},
        {"id": "b", "tur": "komut", "komut": "son", "bagimli": ["a"]},
    ])  # fmt: skip
    depo = AkisDeposu(tmp_path)
    s = await calistir(a, depo, ajan, lambda _k: {"cikis_kodu": 0})
    assert s.durum == "onay_bekliyor" and s.adimlar[0].durum == "onay_bekliyor"
    assert s.adimlar[1].durum == "bekliyor"
    s.adimlar[0].durum = "bekliyor"  # /devam ucunun yaptigi
    s = await calistir(s, depo, ajan, lambda _k: {"cikis_kodu": 0})
    assert s.durum == "basarili" and cagrilar == [("yap", ""), ("yap", "r1")]


async def test_kapanista_yarim_kalan_akis_devam_ettirilebilir(
    app, istemci, veri: Path, tmp_path: Path
) -> None:
    kok = tmp_path / "kok"
    kok.mkdir()
    await istemci.post("/api/projeler", json={"yol": str(kok)})
    a = Akis(ad="t", durum="calisiyor", adimlar=[
        {"id": "a", "tur": "komut", "komut": "echo 1", "durum": "calisiyor"}
    ])  # fmt: skip
    AkisDeposu(veri).kaydet(a)
    liste = (await istemci.get("/api/akislar")).json()["akislar"]
    assert liste[0]["durum"] == "yarim"
    r = await istemci.post(f"/api/akislar/{a.id}/devam")
    assert r.status_code == 200, r.text


def test_akis_listesi_yeniden_eskiye(tmp_path: Path) -> None:
    depo = AkisDeposu(tmp_path)
    adim = {"id": "a", "tur": "komut", "komut": "x"}
    for i, gun in (("a" * 12, "03"), ("c" * 12, "01"), ("b" * 12, "02")):
        depo.kaydet(Akis(id=i, ad=gun, olusturma=f"2026-12-{gun}T10:00:00", adimlar=[adim]))
    assert [a["ad"] for a in depo.liste()] == ["03", "02", "01"]


# ------------------------------------------------------------ proje baglama
async def test_rutin_ve_webhook_gorevi_projesine_bagli_kalir(app, istemci, tmp_path) -> None:
    from test_a11_webhook import _basliklar

    kok = tmp_path / "kok"
    kok.mkdir()
    p = (await istemci.post("/api/projeler", json={"yol": str(kok)})).json()
    gelen: list[dict] = []

    async def baslat(hedef, *_a, **k):
        gelen.append(k)
        return Run(hedef=hedef)

    app.state.ajan_runner.baslat = baslat
    ortak = {"ad": "x", "hedef": "bak", "proje_kok": str(kok)}
    w = (await istemci.post("/api/webhooklar", json=ortak)).json()
    await istemci.post(w["adres"], content=b"x", headers=_basliklar(w["sir"], b"x"))
    z = (
        await istemci.post("/api/zamanlamalar", json=ortak | {"tur": "aralik", "aralik_dk": 5})
    ).json()
    await istemci.post(f"/api/zamanlamalar/{z['id']}/calistir")
    await app.state.zamanlayici_tick(datetime.fromisoformat(z["baslangic"]) + timedelta(minutes=6))
    assert [k.get("proje_id") for k in gelen] == [p["id"]] * 3


# ------------------------------------------------------------ hafiza ve kalici ajanlar
def test_uzun_not_digerlerini_susturmaz(tmp_path: Path) -> None:
    from app.services.hafiza import MAX_SISTEM_KARAKTER, HafizaDeposu

    h = HafizaDeposu(tmp_path)
    h.ekle("Testler pytest ile kosulur.")
    h.ekle("uzun " * 190)  # en yeni ve en ustte: tek basina siniri asar
    m = h.sistem_metni("genel")
    assert "pytest" in m and "uzun uzun" in m and len(m) <= MAX_SISTEM_KARAKTER + 20


def test_gecersiz_ajan_duzenlemesi_listeyi_kilitlemez(tmp_path: Path) -> None:
    from app.agent.ajanlar import AjanDeposu

    d = AjanDeposu(tmp_path)
    a = d.olustur({"ad": "Bir"})
    for kotu in ({"avatar": "cok uzun avatar"}, {"aciklama": "x" * 400}, {"model": None}):
        with pytest.raises(UygulamaHatasi):
            d.duzenle(a.id, kotu)
    assert [x.ad for x in AjanDeposu(tmp_path).liste()] == ["Bir"]
    d.duzenle(a.id, {"aciklama": "tamam"})
    assert d.getir(a.id).aciklama == "tamam"


# ------------------------------------------------------------ LSP
@pytest.mark.skipif(sys.platform != "win32", reason="surucu harfi yalniz Windows'ta")
def test_lsp_tanisi_farkli_yazilan_uri_ile_bulunur() -> None:
    from app.agent.lsp import _tani_anahtari, _uri

    p = Path(__file__)
    bizim = _uri(p)
    sunucu = bizim.replace("file:///" + p.drive, "file:///" + p.drive[0].lower() + "%3A")
    assert sunucu != bizim and _tani_anahtari(sunucu) == _tani_anahtari(bizim)


# ------------------------------------------------------------ ek kodlamasi
@pytest.mark.parametrize("kod", ["cp1254", "utf-16", "utf-8-sig", "utf-8"])
def test_turkce_metin_eki_dogru_okunur(tmp_path: Path, kod: str) -> None:
    from app.services.ekler import EkDeposu

    ek = EkDeposu(tmp_path).kaydet("fiyat.csv", "İş;Şantiye çığ\n".encode(kod))
    assert ek.metin == "İş;Şantiye çığ\n"


# ------------------------------------------------------------ Ollama
async def test_ayni_anda_iki_istek_tek_ollama_baslatir(monkeypatch) -> None:
    from app.services import ollama as ol

    acilan: list = []

    class Surec:
        def __init__(self, *_a, **_k) -> None:
            acilan.append(1)

        def poll(self):
            return None

    async def bekleme(_s: float) -> None:
        await gercek(0)

    async def cevap(_i: httpx.Request) -> httpx.Response:
        kapali = not acilan
        await gercek(0.01)  # iki istek de "kapali" cevabini birlikte alsin
        if kapali:
            raise httpx.ConnectError("kapali")
        return httpx.Response(200, json={"version": "0.40.0"})

    gercek = asyncio.sleep
    monkeypatch.setattr(ol.subprocess, "Popen", Surec)
    monkeypatch.setattr(ol.asyncio, "sleep", bekleme)
    o = ol.Ollama(lambda: "http://127.0.0.1:11435", lambda: 8192, httpx.MockTransport(cevap))
    monkeypatch.setattr(o, "exe", lambda: "ollama")
    r = await asyncio.gather(o.baslat(), o.baslat())
    assert len(acilan) == 1 and all(x["calisiyor"] for x in r)


# ------------------------------------------------------------ OpenAI akil yurutme modelleri
@pytest.mark.parametrize("model", ["o3", "gpt-5"])
def test_openai_akil_yurutme_govdesi(model: str) -> None:
    from app.services.saglayicilar import UyumluLLM

    llm = UyumluLLM("OpenAI", "https://api.openai.com/v1", "k", model, sid="openai")
    g = llm._govde([], "dengeli", 100, temperature=0.3, ornekleme={"top_p": 0.9})
    assert g["max_completion_tokens"] > 100 and g["reasoning_effort"] == "medium"
    assert not {"max_tokens", "temperature", "top_p"} & g.keys()
    llm = UyumluLLM("OpenAI", "https://api.openai.com/v1", "k", "gpt-4o", sid="openai")
    assert {"max_tokens", "temperature"} <= llm._govde([], "kapali", 100).keys()


# ------------------------------------------------------------ yerel model
async def test_yuklenirken_durdurmak_temiz_hata_verir(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from app.services.yerel_llm import SunucuBaslamadi, YerelLLM

    llm = YerelLLM(dizin=tmp_path)

    async def saglikli() -> bool:
        llm._surec = None  # Durdur dugmesi yukleme surerken sureci birakti
        return False

    llm.saglikli = saglikli  # type: ignore[method-assign]
    llm._surec = SimpleNamespace(poll=lambda: None, returncode=None)  # type: ignore[assignment]
    with pytest.raises(SunucuBaslamadi):
        await llm._hazir_bekle(5)


# ------------------------------------------------------------ sembol arama
def test_alt_klasor_aramasi_kok_yollarini_bozmaz(tmp_path: Path) -> None:
    from app.agent.dosyalar import KokKapsami
    from app.agent.sembol_indeks import SembolIndeksi

    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("def baslat():\n    pass\n", encoding="utf-8")
    i = SembolIndeksi(KokKapsami([tmp_path]))
    ilk = i.ara("baslat", klasor="app")["sonuclar"][0]["dosya"]
    assert ilk == i.ara("baslat")["sonuclar"][0]["dosya"] == "app/main.py"


# ------------------------------------------------------------ terminal
async def test_uzun_ciktida_yeni_satirlar_sayacla_gelir(tmp_path: Path) -> None:
    from app.agent.terminal import SPOOL_SATIR, KomutDurumu, KomutIsi, KomutServisi

    s = KomutServisi()
    is_ = KomutIsi(KomutDurumu(komut="x", cwd=str(tmp_path)))
    for n in range(SPOOL_SATIR + 500):
        is_.ekle(f"satir {n}")
    o = s.ozet(is_, satirdan=SPOOL_SATIR + 498)
    assert o["cikti"].splitlines() == [f"satir {SPOOL_SATIR + 498}", f"satir {SPOOL_SATIR + 499}"]
    assert o["toplam_satir"] == SPOOL_SATIR + 500
    assert s.ozet(is_, satirdan=o["toplam_satir"])["cikti"] == ""


async def test_terminal_paneli_bir_saat_calisabilir(tmp_path: Path, monkeypatch) -> None:
    from app.agent.terminal import KomutServisi

    sureler: list[int] = []

    async def surdur(_self, _is, timeout: int) -> None:
        sureler.append(timeout)

    monkeypatch.setattr(KomutServisi, "_surdur", surdur)
    s = KomutServisi()
    for sahip in ("terminal", "run1"):
        is_ = await s.baslat("echo 1", tmp_path, timeout=3600, arka_plan=True, sahip=sahip)
        await is_._gorev
        await is_.durdur()
    assert sureler == [3600, 900]


# ------------------------------------------------------------ sohbet arama
@pytest.mark.parametrize("sorgu", ["istanbul", "İSTANBUL", "ışık", "IŞIK"])
def test_arama_turkce_buyuk_kucuk_harf(tmp_path: Path, sorgu: str) -> None:
    from app.services.oturumlar import Mesaj, Oturum, OturumDeposu

    d = OturumDeposu(tmp_path)
    d.kaydet(Oturum(baslik="İSTANBUL IŞIK", mesajlar=[Mesaj(rol="kullanici", metin="a")]))
    assert len(d.liste(sorgu)) == 1


# ------------------------------------------------------------ gorev akisi ve kuyruk
async def test_tam_akis_ayni_saniyede_biten_durumu_verir(tmp_path: Path) -> None:
    depo = RunDeposu(tmp_path)
    run = depo.kaydet(Run(hedef="x"))
    akis = olay_akisi(depo, run.id, aralik=0)
    ilk = await anext(akis)
    ham = depo.getir(run.id)
    ham.durum, ham.guncelleme = RunDurum.basarili, ilk["run"]["guncelleme"]
    yol = next(p for p in tmp_path.rglob(f"*{run.id}*.json"))
    yol.write_text(json.dumps(ham.model_dump(mode="json")), encoding="utf-8")
    durumlar = [o["run"]["durum"] async for o in akis if o["tur"] == "run"]
    assert durumlar[-1:] == ["basarili"]


async def test_son_cevap_yazilirken_gelen_mesaj_kaybolmaz(tmp_path, proje) -> None:  # noqa: F811
    model = SahteModel([
        {"role": "assistant", "content": "Merhaba!"},
        {"role": "assistant", "content": "Ikinci sorunun cevabi."},
    ])  # fmt: skip
    runner, *_ = kur(tmp_path, proje, model)
    asil, yazildi = runner._model, []

    async def modelden_sonra_yaz(run, *a):
        r = await asil(run, *a)
        if not yazildi:
            yazildi.append(await runner.mesaj(run.id, "bir de sunu soracaktim"))
        return r

    runner._model = modelden_sonra_yaz
    run = await bitir(runner, (await runner.baslat("selam", etkilesimli=True)).id)
    assert run.durum is RunDurum.basarili and run.sonuc.ozet == "Ikinci sorunun cevabi."
    assert "bir de sunu" in str(run.mesajlar) and not run.kuyruk


# ------------------------------------------------------------ kapanis
async def test_kapanista_bir_hata_model_surecini_acik_birakmaz(veri: Path, skill_klasoru) -> None:
    from app.api import uygulama_olustur

    app = uygulama_olustur(veri, gecit=False)
    kapanan: list[str] = []

    async def patla() -> None:
        raise RuntimeError("kapanmadi")

    async def model_kapat() -> None:
        kapanan.append("model")

    app.state.ajan_runner.kapat = patla
    app.state.yonetici.kapat = model_kapat
    async with app.router.lifespan_context(app):
        pass
    assert kapanan == ["model"]
