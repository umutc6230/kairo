"""Gelismis ornekleyiciler (saglayiciya gore istek govdesi, ayar) ve "Devam et" (yarim cevabi
kaldigi yerden surdurme) akisi."""

from __future__ import annotations

import pytest
from conftest import olaylar

from app.services.ayarlar import AyarDeposu, KullaniciAyarlari
from app.services.ollama import OllamaLLM
from app.services.openrouter import OpenRouterLLM
from app.services.oturumlar import Mesaj, OturumDeposu
from app.services.saglayicilar import UyumluLLM
from app.services.sohbet import DURDURULDU, devam_edilebilir
from app.services.yerel_llm import KESILDI_MESAJI, ORNEKLEYICILER, YerelLLM

TAM = {
    "top_k": 40,
    "top_p": 0.9,
    "min_p": 0.05,
    "repeat_penalty": 1.1,
    "presence_penalty": 0.2,
    "frequency_penalty": 0.3,
    "dry_multiplier": 0.8,
    "xtc_probability": 0.5,
    "xtc_threshold": 0.1,
}


# ---------------- ornekleyiciler ----------------
def test_llama_tum_ornekleyicileri_ayni_adla_alir():
    govde = YerelLLM()._govde([], "kapali", 100, ornekleme=TAM | {"top_p": None})
    assert {k: govde[k] for k in TAM if k != "top_p"} == {
        k: v for k, v in TAM.items() if k != "top_p"
    }
    assert "top_p" not in govde and "ornekleme" not in govde  # None gonderilmez


def test_openrouter_tekrar_cezasini_cevirir_dry_xtc_gondermez():
    govde = OpenRouterLLM("anahtar", "x/y")._govde([], "kapali", 100, ornekleme=TAM)
    assert govde["repetition_penalty"] == 1.1 and "repeat_penalty" not in govde
    assert govde["top_k"] == 40 and govde["min_p"] == 0.05
    assert not {"dry_multiplier", "xtc_probability", "xtc_threshold"} & set(govde)


@pytest.mark.parametrize(
    "llm",
    [
        UyumluLLM("Groq", "https://api.groq.com/openai/v1", "a", "m"),
        OllamaLLM("http://127.0.0.1:11435", "qwen3:8b", dusunur=False),
    ],
)
def test_openai_uyumlu_yalniz_standart_alanlar(llm):
    govde = llm._govde([], "kapali", 100, ornekleme=TAM)
    secilen = {k for k in TAM if k in govde}
    assert secilen == {"top_p", "presence_penalty", "frequency_penalty"}


def test_ayar_varsayilan_bos_ve_sinirlar(tmp_path):
    a = KullaniciAyarlari()
    assert a.ornekleme() == {} and all(getattr(a, k) is None for k in ORNEKLEYICILER)
    depo = AyarDeposu(tmp_path)
    assert depo.guncelle({"top_k": 40, "min_p": 0.05}).ornekleme() == {"top_k": 40, "min_p": 0.05}
    assert depo.guncelle({"top_k": None}).ornekleme() == {"min_p": 0.05}  # bos: varsayilana don
    with pytest.raises(ValueError):
        KullaniciAyarlari(top_p=1.5)


async def test_sohbet_istegine_ayarlanan_ornekleyiciler_gider(istemci, sunucu):
    await istemci.put("/api/ayarlar", json={"top_k": 25, "dry_multiplier": 0.8})
    o = (await istemci.post("/api/oturumlar")).json()["id"]
    await istemci.post(f"/api/oturumlar/{o}/mesaj", json={"metin": "Merhaba"})
    son = sunucu.istekler[-1]
    assert son["top_k"] == 25 and son["dry_multiplier"] == 0.8 and "top_p" not in son
    assert "stop" not in son  # durak yalniz devamda


# ---------------- devam ----------------
def m(**kw) -> Mesaj:
    return Mesaj(**{"rol": "asistan", "metin": "Yarim", "model": "gemma4-e4b"} | kw)


def test_devam_edilebilir_kosullari():
    assert devam_edilebilir(m(hata=DURDURULDU))
    assert devam_edilebilir(m(hata=KESILDI_MESAJI))
    assert not devam_edilebilir(m(hata=""))  # tamamlanmis
    assert not devam_edilebilir(m(hata="Sunucu kapali"))  # baska hata
    assert not devam_edilebilir(m(hata=DURDURULDU, metin="  "))  # metin yok
    assert not devam_edilebilir(m(hata=DURDURULDU, model="openrouter:x/y"))  # yerel degil
    assert not devam_edilebilir(m(rol="kullanici", hata=DURDURULDU))
    assert not devam_edilebilir(None)


def yarim_oturum(veri, oturum_id: str, **kw) -> None:
    depo = OturumDeposu(veri)
    o = depo.getir(oturum_id)
    o.mesajlar = [Mesaj(rol="kullanici", metin="Uzun yaz"), m(metin="Birinci kisim", **kw)]
    depo.kaydet(o)


async def test_devam_yarim_cevabi_ayni_mesajda_surdurur(istemci, sunucu, veri):
    oid = (await istemci.post("/api/oturumlar")).json()["id"]
    yarim_oturum(veri, oid, hata=DURDURULDU)
    once = len(sunucu.istekler)
    r = await istemci.post(f"/api/oturumlar/{oid}/devam")
    ol = olaylar(r.text)
    assert ol[-1]["tur"] == "bitti", ol
    istek = sunucu.istekler[once]
    # yarim metin son mesaj olarak assistant rolunde gider (prefill), arac yok, dusunme kapali
    assert istek["messages"][-1] == {"role": "assistant", "content": "Birinci kisim"}
    assert istek["messages"][-2]["role"] == "user" and "tools" not in istek
    assert istek["chat_template_kwargs"] == {"enable_thinking": False}
    assert istek["stop"] == ["<channel|>"]  # Gemma 4: bitmis cevapta bastan baslamasin
    parcalar = "".join(o["metin"] for o in ol if o["tur"] == "parca").rstrip()
    assert parcalar and ol[-1]["mesaj"]["metin"] == "Birinci kisim" + parcalar
    kayit = OturumDeposu(veri).getir(oid).mesajlar
    assert (
        len(kayit) == 2 and kayit[-1].metin == "Birinci kisim" + parcalar and kayit[-1].hata == ""
    )


async def test_devam_reddi_ve_hata_kaydi(istemci, sunucu, veri):
    oid = (await istemci.post("/api/oturumlar")).json()["id"]
    yarim_oturum(veri, oid, hata="")  # tamamlanmis cevap
    r = await istemci.post(f"/api/oturumlar/{oid}/devam")
    assert r.status_code == 422 or "Devam ettirilecek" in r.text
    yarim_oturum(veri, oid, hata=DURDURULDU, model="openrouter:x/y")
    r = await istemci.post(f"/api/oturumlar/{oid}/devam")
    assert "yerel llama.cpp" in r.text
    # sunucu hatasi: yarim metin korunur, hata mesaja yazilir
    yarim_oturum(veri, oid, hata=DURDURULDU)
    sunucu.hata = (500, "patladi")
    r = await istemci.post(f"/api/oturumlar/{oid}/devam")
    assert olaylar(r.text)[-1]["tur"] == "hata"
    son = OturumDeposu(veri).getir(oid).mesajlar[-1]
    assert son.metin == "Birinci kisim" and son.hata
