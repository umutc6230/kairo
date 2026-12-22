"""Sessiz veri kaybi duzeltmeleri: geri alma, yedek, kesik okuma, bozuk JSON, model dosyalari."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time

import httpx
import pytest
from test_a2_araclar import ortam, py_proje  # noqa: F401 - fixture

from app.agent.dosyalar import MAX_SATIR_KARAKTER
from app.exceptions import UygulamaHatasi
from app.services import model_magaza as mm
from app.services.depo import json_oku, json_yaz
from app.services.oturumlar import OturumDeposu
from app.services.yedek import Yedekler
from app.services.yerel_llm import MODELLER


# ---- tasimayi geri alma ----
def _tasi(ortam, py_proje, kaynak="a.txt", hedef="b.txt"):  # noqa: F811
    kayit, *_ = ortam
    cp = kayit.yazma.dosya_tasi(kaynak, hedef)["checkpoint"]
    return kayit.yazma.checkpointler, cp


def test_tasima_geri_alma_kullanici_degisikligini_silmez(ortam, py_proje):  # noqa: F811
    (py_proje / "a.txt").write_text("eski", encoding="utf-8")
    depo, cp = _tasi(ortam, py_proje)
    (py_proje / "b.txt").write_text("kullanicinin yazdigi", encoding="utf-8")
    assert depo.onizle(cp)["cakisma_var"]
    sonuc = depo.geri_al(cp)
    assert sonuc["cakisan"] and not sonuc["geri_alinan"]
    assert (py_proje / "b.txt").read_text(encoding="utf-8") == "kullanicinin yazdigi"
    assert not (py_proje / "a.txt").exists()


def test_tasima_geri_alma_degismemisse_calisir(ortam, py_proje):  # noqa: F811
    (py_proje / "a.txt").write_text("eski", encoding="utf-8")
    depo, cp = _tasi(ortam, py_proje)
    assert not depo.onizle(cp)["cakisma_var"]
    assert depo.geri_al(cp)["tamam"]
    assert (py_proje / "a.txt").read_text(encoding="utf-8") == "eski"
    assert not (py_proje / "b.txt").exists()


def test_klasor_tasima_geri_alma(ortam, py_proje):  # noqa: F811
    (py_proje / "d").mkdir()
    (py_proje / "d" / "x.txt").write_text("1", encoding="utf-8")
    depo, cp = _tasi(ortam, py_proje, "d", "e")
    (py_proje / "e" / "yeni.txt").write_text("kullanici", encoding="utf-8")
    assert depo.geri_al(cp)["tamam"]
    assert (py_proje / "d" / "x.txt").read_text(encoding="utf-8") == "1"
    assert (py_proje / "d" / "yeni.txt").read_text(encoding="utf-8") == "kullanici"
    assert not (py_proje / "e").exists()


def test_klasor_geri_alma_eski_yer_doluysa_dokunmaz(ortam, py_proje):  # noqa: F811
    (py_proje / "d").mkdir()
    depo, cp = _tasi(ortam, py_proje, "d", "e")
    (py_proje / "d").mkdir()
    (py_proje / "d" / "yeni.txt").write_text("kullanici", encoding="utf-8")
    assert depo.onizle(cp)["cakisma_var"] and not depo.geri_al(cp)["tamam"]
    assert (py_proje / "d" / "yeni.txt").exists() and (py_proje / "e").is_dir()


# ---- yedek ----
def _sohbetler(tmp_path, adet=2):
    depo = OturumDeposu(tmp_path)
    return depo, [depo.olustur() for _ in range(adet)]


def test_bozuk_sohbet_digerlerinin_yedegini_engellemez(tmp_path):
    depo, (saglam, bozuk) = _sohbetler(tmp_path)
    y = Yedekler(depo)
    for _ in range(7):
        assert y.olustur() == 0
        time.sleep(0.02)  # ad zaman damgasidir; Windows saati ~15 ms adimla ilerler
    depo._yol(bozuk.id).write_text('{"id": "yarim', encoding="utf-8")
    assert y.olustur() == 1
    # bozuk sohbetin son saglam kopyasi eski yedeklerde: bozukken eski yedek silinmez
    assert len(y.liste()) == 8
    assert y.isle(y.liste()[0]) == 1
    assert y.isle(y.liste()[-1]) == 2
    assert saglam.id


def test_hic_okunabilir_sohbet_yoksa_bos_yedek_olusmaz(tmp_path):
    depo, (tek,) = _sohbetler(tmp_path, 1)
    depo._yol(tek.id).write_text("bozuk", encoding="utf-8")
    y = Yedekler(depo)
    with pytest.raises(UygulamaHatasi, match="okunabilir"):
        y.olustur()
    assert y.liste() == []


# ---- kesik okuma ----
def test_karakter_sinirinda_tam_satirda_durur_ve_devam_edilir(ortam, py_proje):  # noqa: F811
    kayit, *_ = ortam
    (py_proje / "genis.txt").write_text(
        "\n".join(f"SATIR{i} " + "x" * 300 for i in range(1, 401)), encoding="utf-8"
    )
    gorulen, bas = [], 1
    while bas:
        r = kayit.okuma.dosya_oku("genis.txt", baslangic_satir=bas)
        satirlar = r["icerik"].splitlines()
        assert r["satir_bitis"] == int(satirlar[-1].split("\t")[0])
        assert all(s.endswith("x" * 300) for s in satirlar)
        gorulen += [s.split("\t")[1].split()[0] for s in satirlar]
        assert r["truncated"] == (r["satir_bitis"] < 400)
        bas = r["sonraki_satir"]
    assert gorulen == [f"SATIR{i}" for i in range(1, 401)]


def test_kisaltilan_uzun_satir_bildirilir(ortam, py_proje):  # noqa: F811
    kayit, *_ = ortam
    (py_proje / "tek.txt").write_text(
        "kisa\n" + "y" * (MAX_SATIR_KARAKTER + 5) + "\nson\n", encoding="utf-8"
    )
    assert kayit.okuma.dosya_oku("tek.txt")["kisaltilan_satirlar"] == [2]
    (py_proje / "kisa.txt").write_text("kisa\n", encoding="utf-8")
    assert "kisaltilan_satirlar" not in kayit.okuma.dosya_oku("kisa.txt")


# ---- bozuk JSON ----
def test_bozuk_json_ustune_yazilmadan_saklanir(tmp_path):
    yol = tmp_path / "hafiza.json"
    bozuk = b'[{"not": "onemli"}, {"not": '
    yol.write_bytes(bozuk)
    assert json_oku(yol, []) == []
    assert [p.name for p in tmp_path.iterdir()] == ["hafiza.json"]  # yalniz okumak dosya uretmez
    json_yaz(yol, [1])
    json_yaz(yol, [1, 2])
    kopyalar = list(tmp_path.glob("hafiza.json.bozuk-*"))
    assert len(kopyalar) == 1 and kopyalar[0].read_bytes() == bozuk
    assert json.loads(yol.read_text(encoding="utf-8")) == [1, 2]


# ---- ayni adli model dosyalari ----
MMPROJ = "mmproj-F16.gguf"


@pytest.fixture
def magaza(tmp_path, monkeypatch):
    monkeypatch.setattr(mm.Indirici, "disk_bos_gb", lambda _self: None)  # makinenin diski onemsiz
    depolar = {
        "u/A-GGUF": {"A-Q4_K_M.gguf": b"GGUF-A", MMPROJ: b"GGUF-A-proj"},
        "u/B-GGUF": {"B-Q4_K_M.gguf": b"GGUF-B", MMPROJ: b"GGUF-B-projektor"},
        "u/C-GGUF": {"C-Q4_K_M.gguf": b"GGUF-C", MMPROJ: b"GGUF-A-proj"},
        "baska/A-GGUF": {"A-Q4_K_M.gguf": b"GGUF-baska-A"},
    }

    def hf(r: httpx.Request) -> httpx.Response:
        if r.url.path.startswith("/api/models/"):
            d = depolar[r.url.path.removeprefix("/api/models/")]
            return httpx.Response(200, json={"siblings": [
                {"rfilename": ad, "size": len(v), "lfs": {"sha256": hashlib.sha256(v).hexdigest()}}
                for ad, v in d.items()]})  # fmt: skip
        repo, _, ad = r.url.path.lstrip("/").partition("/resolve/main/")
        return httpx.Response(200, content=depolar[repo][ad])

    klasor = tmp_path / "llm"
    kayit = mm.ModelKaydi(tmp_path)
    onceki = set(MODELLER)
    m = mm.Magaza(httpx.AsyncClient(transport=httpx.MockTransport(hf)))
    yield mm.Indirici(m, kayit, lambda: klasor), klasor / "models"
    for k in set(MODELLER) - onceki:
        MODELLER.pop(k)


async def _indir(indirici, *repolar):
    isler = [await indirici.baslat(r) for r in repolar]
    await asyncio.gather(*(indirici._gorevler[i.id] for i in isler))
    assert [i.durum for i in isler] == ["bitti"] * len(isler), [i.hata for i in isler]
    return [MODELLER[i.anahtar] for i in isler]


@pytest.mark.parametrize("birlikte", [False, True])
async def test_ayni_adli_mmproj_ezilmez(magaza, birlikte):
    indirici, klasor = magaza
    if birlikte:
        a, b = await _indir(indirici, "u/A-GGUF", "u/B-GGUF")
    else:
        [a], [b] = await _indir(indirici, "u/A-GGUF"), await _indir(indirici, "u/B-GGUF")
    assert (klasor / a.mmproj).read_bytes() == b"GGUF-A-proj"
    assert (klasor / b.mmproj).read_bytes() == b"GGUF-B-projektor"
    indirici.sil(b.anahtar)
    assert (klasor / a.mmproj).exists() and not (klasor / b.mmproj).exists()


async def test_ortak_dosya_son_kullanan_silinince_gider(magaza):
    indirici, klasor = magaza
    [a], [c] = await _indir(indirici, "u/A-GGUF"), await _indir(indirici, "u/C-GGUF")
    assert a.mmproj == c.mmproj  # icerik ayni: diskte tek kopya
    assert MMPROJ not in indirici.sil(a.anahtar)["silindi"]
    assert (klasor / c.mmproj).exists()
    assert MMPROJ in indirici.sil(c.anahtar)["silindi"]


async def test_ayni_adli_depolar_ayri_kayit_olur(magaza):
    indirici, klasor = magaza
    [a], [b] = await _indir(indirici, "u/A-GGUF"), await _indir(indirici, "baska/A-GGUF")
    assert a.anahtar != b.anahtar
    assert (klasor / a.dosya).read_bytes() == b"GGUF-A"
    assert (klasor / b.dosya).read_bytes() == b"GGUF-baska-A"
    [tekrar] = await _indir(indirici, "baska/A-GGUF")  # yeniden indirme ayni kaydi gunceller
    assert (tekrar.anahtar, tekrar.dosya) == (b.anahtar, b.dosya)
