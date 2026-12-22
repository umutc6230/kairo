"""Guvenilirlik: tek bir hata turu, kanali, rutini ya da calisan gorevi dusurmemeli."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
import psutil
import pytest
from arayuz import CHROME_YOK, arayuz  # noqa: F401 - fixture
from test_a3_ajan import SahteModel, bitir, cagri, kur, proje  # noqa: F401 - fixture
from test_a13_kapi import AGAC

from app.agent import cli_ajan
from app.agent.runner import AdimDurum, Run, RunDeposu, RunDurum
from app.agent.zamanlayici import Zamanlayici
from app.api import uygulama_olustur
from app.services.sohbet import arac_calistir, baglami_darat, gorsel_mesaji
from app.services.tek_ornek import sahiplen
from app.services.telegram import TelegramKanali
from app.services.yerel_llm import ModelCevapHatasi, YerelLLM


# ------------------------------------------------------------ bitis kosullu rutin
async def test_bitis_kosullu_rutin_hedefte_durur_ve_yeniden_acilabilir(app, veri, tmp_path) -> None:
    zamanlayici = Zamanlayici(veri)
    z = zamanlayici.ekle({
        "ad": "izle", "hedef": "surumu izle", "proje_kok": str(tmp_path), "tur": "aralik",
        "aralik_dk": 60, "bitis_kosulu": "v2 cikti"})  # fmt: skip
    assert await app.state.zamanlayici_tick() == []  # hic calismamis rutin turu dusurmez

    run = Run(hedef="x", durum=RunDurum.basarili)
    run.sonuc.ozet = "HEDEF_TAMAM\nv2 yayinda"
    app.state.run_deposu.kaydet(run)
    v = zamanlayici._oku()
    v["gecmis"].append({"anahtar": "a", "zamanlama": z.id, "plan": "", "deneme": 1,
                        "run_id": run.id, "durum": "basarili",
                        "zaman": z.baslangic})  # fmt: skip
    zamanlayici._yaz(v)
    await app.state.zamanlayici_tick()
    son = zamanlayici.liste()[0]
    assert not son.aktif and son.tamamlandi

    zamanlayici.guncelle(z.id, {"aktif": True})  # eski sonuc yeniden durdurmaz
    await app.state.zamanlayici_tick()
    assert zamanlayici.liste()[0].aktif


# ------------------------------------------------------------ kopan model baglantisi
class _Kopan(httpx.AsyncByteStream):
    async def __aiter__(self):
        yield b'data: {"choices":[{"delta":{"content":"yarim cevap"}}]}\n\n'
        raise httpx.ReadError("baglanti koptu")


@pytest.mark.parametrize("yontem", ["akis", "akis_olaylari"])
async def test_kopan_akis_model_hatasi_olur(yontem) -> None:
    llm = YerelLLM(transport=httpx.MockTransport(lambda r: httpx.Response(200, stream=_Kopan())))
    gelen = []
    with pytest.raises(ModelCevapHatasi, match="koptu"):
        async for x in getattr(llm, yontem)([{"role": "user", "content": "s"}]):
            gelen.append(x)
    assert gelen


async def test_kopan_istek_model_hatasi_olur() -> None:
    def kop(r: httpx.Request) -> httpx.Response:
        raise httpx.RemoteProtocolError("sunucu kapatti", request=r)

    llm = YerelLLM(transport=httpx.MockTransport(kop))
    with pytest.raises(ModelCevapHatasi, match="koptu"):
        await llm.sohbet([{"role": "user", "content": "s"}])
    with pytest.raises(ModelCevapHatasi, match="koptu"):
        await llm.token_say("s")


# ------------------------------------------------------------ arac istisnasi
@pytest.mark.parametrize("arguman", ['{"yol": 5}', "[1]", '"metin"'])
async def test_sohbette_arac_istisnasi_modele_hata_olarak_doner(arguman) -> None:
    def arac(yol=None) -> dict:
        return {"sonuc": yol.strip()}

    c = {"id": "1", "function": {"name": "arac", "arguments": arguman}}
    mesaj, kayit = await arac_calistir(c, {"arac": arac}, lambda _o: None, {})
    assert kayit["durum"] == "hata" and "AttributeError" in mesaj["content"]


async def test_gorevde_arac_istisnasi_gorevi_dusurmez(tmp_path, proje) -> None:  # noqa: F811
    model = SahteModel([
        cagri("proje_dosya_oku", yol=5),
        cagri("proje_dosya_oku", yol="src/hesap.py"),
        cagri("gorevi_bitir", ozet="okundu", kanit_adimlari=[2]),
    ])  # fmt: skip
    runner, *_ = kur(tmp_path, proje, model)
    run = await bitir(runner, (await runner.baslat("dosyayi oku")).id)
    assert run.adimlar[0].durum is AdimDurum.hata
    assert run.adimlar[1].durum is AdimDurum.tamam, run.hata


# ------------------------------------------------------------ baglam kirpma
def test_baglam_kirpma_gorevi_ve_son_arac_turunu_korur() -> None:
    def tur(i: int) -> list[dict]:
        f = {"name": "oku", "arguments": json.dumps({"yol": "x" * 900})}
        return [
            {"role": "assistant", "content": "", "tool_calls": [{"id": str(i), "function": f}]},
            {"role": "tool", "tool_call_id": str(i), "content": "y" * 150},
        ]

    gorev = {"role": "user", "content": "ASIL GOREV"}
    mesajlar = [{"role": "system", "content": "s"}, {"role": "user", "content": "eski " * 200}]
    mesajlar += [{"role": "assistant", "content": "eski cevap"}, gorev]
    for i in range(12):
        mesajlar += tur(i)
    for son in ([], [gorsel_mesaji([{"yol": "a.png", "url": "data:"}])]):
        yeni = baglami_darat([*mesajlar, *son], 2000, 0, lambda _o: None)
        assert len(yeni) < len(mesajlar)
        assert gorev in yeni and yeni[0]["role"] == "system"
        assert any(m.get("tool_call_id") == "11" for m in yeni)
        assert yeni[-1].get("role") == ("user" if son else "tool")


# ------------------------------------------------------------ iptal
async def test_iptal_alt_ajanin_komutunu_da_durdurur(tmp_path, proje) -> None:  # noqa: F811
    (proje / "agac.py").write_text(AGAC, encoding="utf-8")
    model = SahteModel([
        cagri("alt_ajan", gorev="uzun is", araclar=["komut_calistir"]),
        cagri("komut_calistir", komut=f'"{sys.executable}" agac.py', timeout=120),
    ])  # fmt: skip
    runner, *_ = kur(tmp_path, proje, model)
    run = await runner.baslat("devret")
    dosya = proje / "pidler.txt"
    for _ in range(300):
        if dosya.exists() and len(dosya.read_text().split()) == 2:
            break
        await asyncio.sleep(0.05)
    pidler = [int(x) for x in dosya.read_text().split()]
    run = await runner.iptal(run.id)
    assert run.durum is RunDurum.iptal
    for _ in range(50):
        if not any(psutil.pid_exists(p) for p in pidler):
            break
        await asyncio.sleep(0.1)
    assert not [p for p in pidler if psutil.pid_exists(p)]


# ------------------------------------------------------------ telegram
async def test_telegram_gonderim_hatasi_kanali_oldurmez_ve_mesaji_tekrarlamaz(tmp_path) -> None:
    islenen: list[str] = []
    ofsetler: list[int] = []

    async def bot(r: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.005)  # anlik cevap olay dongusunu bos birakmaz
        g = json.loads(r.content or b"{}")
        if r.url.path.endswith("/getMe"):
            return httpx.Response(200, json={"ok": True, "result": {"username": "b"}})
        if r.url.path.endswith("/sendMessage"):
            return httpx.Response(403, json={"ok": False, "description": "bot engellendi"})
        ofsetler.append(g["offset"])
        yeni = [{"update_id": i, "message": {"text": f"m{i}", "chat": {"id": 7}}}
                for i in (1, 2, 3) if i >= g["offset"]]  # fmt: skip
        return httpx.Response(200, json={"ok": True, "result": yeni[:2]})

    async def isle(_chat, metin, _ad) -> str:
        islenen.append(metin)
        return "cevap"

    t = TelegramKanali(tmp_path, transport=httpx.MockTransport(bot))
    t.kaydet({"token": "123456:ABCDEFGHIJKLMNOP", "izinli": ["7"], "aktif": True})
    t.baslat(isle)
    for _ in range(100):
        if len(islenen) >= 3:
            break
        await asyncio.sleep(0.02)
    assert islenen == ["m1", "m2", "m3"]
    d = t.durum()
    t.durdur()
    assert d["calisiyor"] and t.ayar()["ofset"] == 4


# ------------------------------------------------------------ codex oturumu
async def test_codex_ikinci_mesaj_onceki_oturum_kaydini_bulur(tmp_path, monkeypatch) -> None:
    ev = tmp_path / "ev"
    (ev / ".codex").mkdir(parents=True)
    monkeypatch.setattr(Path, "home", classmethod(lambda _c: ev))
    betik = tmp_path / "codex.py"
    betik.write_text(
        """import json, os, pathlib, sys
kok = pathlib.Path(os.environ["CODEX_HOME"]) / "sessions" / "2026" / "12" / "22"
f = kok / "rollout-2026-12-22T10-00-00-T1.jsonl"
if "resume" in sys.argv and not f.exists():
    print(json.dumps({"type": "error", "message": "no rollout found"})); sys.exit(1)
kok.mkdir(parents=True, exist_ok=True)
with f.open("a") as d:
    d.write("tur\\n")
print(json.dumps({"type": "thread.started", "thread_id": "T1"}))
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "tamam"}}))
print(json.dumps({"type": "turn.completed"}))
""",
        encoding="utf-8",
    )
    monkeypatch.setattr(cli_ajan, "codex_komutu", lambda: [sys.executable, str(betik)])
    izin = {"url": "http://127.0.0.1:9", "anahtar": "k"}
    s = await cli_ajan.calistir("codex", "bir", tmp_path / "is", izin=izin)
    assert (s.durum, s.oturum) == ("basarili", "T1")
    s = await cli_ajan.calistir("codex", "iki", tmp_path / "is", oturum="T1", izin=izin)
    assert s.durum == "basarili", s.ozet
    kayit = list((ev / ".codex" / "sessions").rglob("*.jsonl"))
    assert len(kayit) == 1 and kayit[0].read_text() == "tur\ntur\n"


# ------------------------------------------------------------ ayni veri klasorunde iki Kairo
def test_veri_klasorunun_tek_sahibi_olur(tmp_path) -> None:
    ilk = sahiplen(tmp_path)
    assert ilk is not None and sahiplen(tmp_path) is None
    ilk.close()
    ikinci = sahiplen(tmp_path)
    assert ikinci is not None
    ikinci.close()


def test_ikinci_kopya_calisan_gorevi_duraklatmaz(tmp_path) -> None:
    depo = RunDeposu(tmp_path)
    run = depo.kaydet(Run(hedef="suruyor", durum=RunDurum.calisiyor))
    uygulama_olustur(tmp_path, gecit=False, sahip=False)
    assert depo.getir(run.id).durum is RunDurum.calisiyor
    uygulama_olustur(tmp_path, gecit=False)
    assert depo.getir(run.id).durum is RunDurum.duraklatildi


async def test_acik_pencere_one_getirilir(app, istemci) -> None:
    assert (await istemci.post("/api/pencere/one")).json() == {"pencere": False}
    app.state.one_getir = lambda: True
    assert (await istemci.post("/api/pencere/one")).json() == {"pencere": True}


# ------------------------------------------------------------ cok sayida canli gorev
@CHROME_YOK
def test_cok_canli_gorev_arayuzu_kilitlemez(arayuz) -> None:  # noqa: F811
    depo = RunDeposu(arayuz.tmp / "veri")
    idler = [depo.kaydet(Run(hedef=f"is {i}", durum=RunDurum.calisiyor)).id for i in range(9)]
    sonuc = arayuz.s.evaluate(
        """async (idler) => {
          const { sohbetteGorevGoster } = await import("/web/gorevler.js");
          const { api } = await import("/web/ortak.js");
          window.kaplar = idler.map((id) => {
            const d = document.body.appendChild(document.createElement("div"));
            sohbetteGorevGoster(d, id);
            return d;
          });
          await new Promise((r) => setTimeout(r, 1500));
          const sure = new Promise((r) => setTimeout(() => r("kilitlendi"), 4000));
          return Promise.race([api("/api/durum").then(() => "cevap"), sure]);
        }""",
        idler,
    )
    assert sonuc == "cevap"
    # akis payi alamayan kartlar da cizilir ve guncellenir
    arayuz.bekle(lambda: arayuz.s.evaluate("kaplar.every((k) => k.innerText.trim())"), 10)
    son = depo.getir(idler[-1])
    son.durum = RunDurum.basarili
    son.sonuc.ozet = "BITTI-OZETI"
    depo.kaydet(son)
    arayuz.bekle(lambda: "BITTI-OZETI" in arayuz.s.evaluate("kaplar.at(-1).innerText"), 10)
