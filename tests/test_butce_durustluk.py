"""Butce ve durustluk: yarida kalan cevap da para harcar; yapilmayan is basari sayilmaz."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from conftest import olaylar
from test_a3_ajan import SahteModel, bitir, cagri, kur, proje  # noqa: F401 - fixture

from app.agent.runner import RunDurum
from app.api import uygulama_olustur
from app.services.ayarlar import AyarDeposu

MODEL = "ucretli/model"


class _Parcali(httpx.AsyncByteStream):
    def __init__(self, parcalar: list[dict], kop: bool) -> None:
        self.parcalar, self.kop = parcalar, kop

    async def __aiter__(self):
        for p in self.parcalar:
            yield f"data: {json.dumps(p)}\n\n".encode()
        if self.kop:
            raise httpx.ReadError("koptu")


def _or(r: httpx.Request) -> httpx.Response:
    """1. cagri: arac + kesin ucret; 2. cagri: metin gelirken kopar (ucret bilgisi gelmez)."""
    if r.url.path.endswith("/models"):
        fiyat = {"prompt": "0.001", "completion": "0.002"}
        m = {"id": MODEL, "context_length": 100000, "pricing": fiyat,
             "supported_parameters": ["tools"]}  # fmt: skip
        return httpx.Response(200, json={"data": [m]})
    if not r.url.path.endswith("/chat/completions"):
        return httpx.Response(200, json={"data": {}})
    g = json.loads(r.content)
    if any(m["role"] == "tool" for m in g["messages"]):
        parca = {"choices": [{"delta": {"content": "yarim cevap metni"}}]}
        return httpx.Response(200, stream=_Parcali([parca], kop=True))
    f = {"name": "hesapla", "arguments": '{"ifade": "2+2"}'}
    cagri_ = {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "a", "function": f}]}}]}
    son = {"choices": [], "usage": {"cost": 0.25, "total_tokens": 10}}
    return httpx.Response(200, stream=_Parcali([cagri_, son], kop=False))


@pytest.fixture
async def ucretli(veri: Path, skill_klasoru):
    app = uygulama_olustur(veri, or_transport=httpx.MockTransport(_or), gecit=False)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1",
        headers={"X-YAS-Oturum": app.state.oturum_anahtari},
    ) as c:
        await c.put("/api/openrouter/anahtar", json={"anahtar": "sk-or-v1-" + "a" * 40})
        AyarDeposu(veri).guncelle(
            {"saglayici": "openrouter", "or_model": MODEL, "skiller_acik": False}
        )
        assert (await c.get("/api/openrouter/modeller")).status_code == 200
        yield app, c


async def test_yarida_kalan_cevabin_harcamasi_yazilir(ucretli) -> None:
    app, c = ucretli
    o = (await c.post("/api/oturumlar")).json()["id"]
    tum = olaylar((await c.post(f"/api/oturumlar/{o}/mesaj", json={"metin": "2+2 kac"})).text)
    assert tum[-1]["tur"] == "hata", tum[-3:]
    son = (await c.get(f"/api/oturumlar/{o}")).json()["mesajlar"][-1]
    assert son["metin"] == "yarim cevap metni"
    # biten cagri kesin (0.25), kopan cagri liste fiyatindan tahmini
    assert son["istatistik"]["maliyet_usd"] > 0.25 and son["istatistik"]["maliyet_tahmini"]
    bugun = app.state.run_deposu.harcamalar.bugun()
    assert bugun == pytest.approx(son["istatistik"]["maliyet_usd"], abs=1e-5)


async def test_durdurulan_cevabin_harcamasi_yazilir(ucretli) -> None:
    from app.services.sohbet import MesajIstegi

    app, c = ucretli
    o = (await c.post("/api/oturumlar")).json()["id"]
    akis = app.state.sohbet.mesaj_gonder(o, MesajIstegi(metin="2+2 kac"))
    async for olay in akis:
        if olay["tur"] == "arac_sonucu":  # ilk ucretli cagri bitti
            break
    await akis.aclose()
    son = (await c.get(f"/api/oturumlar/{o}")).json()["mesajlar"][-1]
    assert son["rol"] == "asistan" and son["istatistik"]["maliyet_usd"] >= 0.25


# ------------------------------------------------------------ yapilmayan is
@pytest.mark.parametrize(
    "soz",
    [
        "Tamam, hemen düzeltiyorum.", "Dosyayı inceleyeceğim.", "Hatayı düzelttim, testler geçti.",
        "İnceliyorum...", "Let me check the file first.", "I've fixed the bug.",
    ],
)  # fmt: skip
async def test_aracsiz_is_iddiasi_basari_sayilmaz(tmp_path, proje, soz) -> None:  # noqa: F811
    model = SahteModel([{"role": "assistant", "content": soz} for _ in range(8)])
    runner, *_ = kur(tmp_path, proje, model)
    run = await bitir(runner, (await runner.baslat("hatayi duzelt", etkilesimli=True)).id)
    assert run.durum is RunDurum.dogrulanmadi and not run.sonuc.dogrulandi


async def test_is_sozunden_sonra_model_ise_yonlendirilir(tmp_path, proje) -> None:  # noqa: F811
    model = SahteModel([
        {"role": "assistant", "content": "Önce dosyaya bakıyorum."},
        cagri("proje_dosya_oku", yol="src/hesap.py"),
        cagri("gorevi_bitir", ozet="okundu", kanit_adimlari=[1]),
    ])  # fmt: skip
    runner, *_ = kur(tmp_path, proje, model)
    run = await bitir(runner, (await runner.baslat("dosyaya bak", etkilesimli=True)).id)
    assert run.durum is RunDurum.basarili and run.sonuc.kanit == [1]


async def test_aracsiz_bitirmede_is_iddiasi_dogrulanmaz(tmp_path, proje) -> None:  # noqa: F811
    model = SahteModel([cagri("gorevi_bitir", ozet="Hatayı düzelttim.", kanit_adimlari=[])])
    runner, *_ = kur(tmp_path, proje, model)
    run = await bitir(runner, (await runner.baslat("hatayi duzelt", etkilesimli=True)).id)
    assert run.durum is RunDurum.dogrulanmadi


@pytest.mark.parametrize(
    "cevap",
    [
        "Merhaba! Nasıl yardımcı olabilirim?", "Bunu yapamıyorum, internet erişimim yok.",
        "Dosyayı düzeltebilirim, ister misin?", "Listeye eklemek için append kullan.",
        "Let me know if you need more.", "Bence ikinci yol daha iyi, öneriyorum.",
    ],
)  # fmt: skip
async def test_duz_cevap_tek_turda_basarili(tmp_path, proje, cevap) -> None:  # noqa: F811
    model = SahteModel([{"role": "assistant", "content": cevap}])
    runner, *_ = kur(tmp_path, proje, model)
    run = await bitir(runner, (await runner.baslat("soru", etkilesimli=True)).id)
    assert run.durum is RunDurum.basarili and len(model.gorulen) == 1
