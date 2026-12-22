"""Gizlilik ve onay duzeltmeleri: gizli proje, guven, kendi arayuzu, komut, git, plugin."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import pytest
from test_a7_plugin import plugin

from app.agent import masaustu as ms
from app.agent import tarayici as tr
from app.agent import web
from app.agent import worktree as wt
from app.agent.dosyalar import KokKapsami
from app.agent.git_araclari import GitAraclari
from app.agent.hooks import HookDeposu
from app.agent.policy import Istek, Karar, PolitikaMotoru, YanEtki, gelistirici_komutu_mu
from app.agent.webhook import WebhookDeposu, WebhookHatasi, imza
from app.agent.workspaces import CalismaAlani, Guven, Mod, WorkspaceDeposu
from app.exceptions import UygulamaHatasi, YetkiYok
from app.services import dpapi
from app.services.oturumlar import Mesaj
from app.services.pluginler import PluginDeposu
from app.services.sirlar import SirKasasi
from app.services.yerel_llm import MODELLER

BULUT = "anthropic/claude-sonnet-4"


def _git(kok: Path, *a: str) -> None:
    subprocess.run(["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                   check=True, capture_output=True)  # fmt: skip


# ------------------------------------------------- gizli proje: yan model cagrilari


@pytest.fixture
async def gizli(app, istemci, tmp_path):
    """OpenRouter secili + gizli proje; kullanilan modelleri kaydeder."""
    (tmp_path / "g").mkdir()
    a = (await istemci.post("/api/projeler", json={"yol": str(tmp_path / "g")})).json()
    await istemci.put(f"/api/projeler/{a['id']}/gizli", json={"gizli_proje": True})
    ayar = app.state.yonetici.ayarlar.oku()
    app.state.yonetici.ayarlar.yaz(
        ayar.model_copy(update={"saglayici": "openrouter", "or_model": BULUT})
    )
    kullanilan: list[str] = []

    class Sahte:
        son_kullanim = {"cost": 0.25, "total_tokens": 100}

        async def json_cikti(self, *_a, **_k):
            return {"oneri": "devam et", "ozet": "", "bulgular": []}

        async def metin(self, *_a, **_k):
            return "kisa ozet"

    @asynccontextmanager
    async def kullan(model=None):
        kullanilan.append(model or app.state.yonetici.ayarlar.oku().aktif_model)
        yield Sahte()

    app.state.yonetici.kullan = kullan
    return a, kullanilan


async def test_oneri_ve_ozet_gizli_projede_buluta_gitmez(app, istemci, gizli) -> None:
    alan, kullanilan = gizli
    depo = app.state.sohbet.oturumlar
    o = depo.olustur(alan["id"])
    o.mesajlar = [Mesaj(rol=r, metin="gizli") for r in ("kullanici", "asistan", "kullanici")]
    depo.kaydet(o)
    await istemci.post("/api/projeler/kapat")  # aktif proje degil, SOHBETIN projesi belirler
    govde = {"kullanici": "a", "asistan": "b", "oturum_id": o.id}
    assert (await istemci.post("/api/sonraki-oneri", json=govde)).json()["oneri"] == "devam et"
    assert (await istemci.post(f"/api/oturumlar/{o.id}/ozetle")).status_code == 200
    assert len(kullanilan) == 2 and all(m in MODELLER for m in kullanilan)


async def test_review_gizli_projede_yerel_ve_maliyeti_yazilir(app, istemci, gizli, tmp_path):
    _, kullanilan = gizli
    kok = tmp_path / "g"
    _git(kok, "init")
    (kok / "a.py").write_text("x = 1\n", encoding="utf-8")
    _git(kok, "add", ".")
    _git(kok, "commit", "-m", "ilk")
    (kok / "a.py").write_text("x = 2\n", encoding="utf-8")
    once = app.state.sohbet.gunluk_maliyet()
    assert (await istemci.post("/api/review")).status_code == 200
    assert kullanilan and all(m in MODELLER for m in kullanilan)
    assert app.state.sohbet.gunluk_maliyet() == pytest.approx(once + 0.25)


async def test_gizli_yedek_openrouter_seciliyken_yerel_modeli_acar(app, sunucu) -> None:
    from app.services.yonlendirici import model_sec

    y = app.state.yonetici
    ayar = y.ayarlar.oku().model_copy(update={"saglayici": "openrouter", "or_model": BULUT})
    y.ayarlar.yaz(ayar)
    model, uyari = model_sec(BULUT, ayar, CalismaAlani(gizli_proje=True))
    assert uyari and model in MODELLER
    async with y.kullan(model) as llm:
        assert llm.model == model
    with pytest.raises(UygulamaHatasi, match="OpenRouter"):  # dogrudan yerel secim hala kapali
        async with y.kullan(ayar.model):
            pass


# ------------------------------------------------- guven


def test_projeyi_yeniden_acmak_guveni_dusurmez(tmp_path) -> None:
    (tmp_path / "p").mkdir()
    d = WorkspaceDeposu(tmp_path)
    assert d.ac(str(tmp_path / "p")).guven is Guven.sinirli
    d.ac(str(tmp_path / "p"), guven=Guven.guvenilir)
    assert d.ac(str(tmp_path / "p")).guven is Guven.guvenilir


async def test_api_menuden_gecis_guveni_korur(istemci, tmp_path) -> None:
    (tmp_path / "p").mkdir()
    yol = str(tmp_path / "p")
    await istemci.post("/api/projeler", json={"yol": yol, "guven": "guvenilir"})
    assert (await istemci.post("/api/projeler", json={"yol": yol})).json()["guven"] == "guvenilir"


# ------------------------------------------------- Kairo'nun kendi arayuzu ve verisi


class SahteTarayici:
    def __init__(self, adres: str) -> None:
        self.adres, self.ad, self.gidilen, self.tiklanan = adres, "Kaydet", [], []
        self.yasak = lambda _u: False

    def git(self, url: str) -> dict:
        self.gidilen.append(url)
        return {}

    def eleman(self, ref: str) -> dict:
        return {"adres": self.adres, "etiket": "button", "ad": self.ad}

    def eylem(self, tur: str, ref: str, deger: str = "", dosya=None) -> dict:
        self.tiklanan.append(ref)
        return {"tamam": True}


def _tarayici(tmp_path: Path, adres: str):
    alan = CalismaAlani(id="t" * 12, kokler=[str(tmp_path)], guven=Guven.guvenilir,
                        mod=Mod.otomatik)  # fmt: skip
    p = PolitikaMotoru(tmp_path)
    t = SahteTarayici(adres)
    return t, p, tr.isleyiciler(t, p, alan, KokKapsami([tmp_path]), tmp_path / "e")


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "[::1]"])
def test_ajan_kairo_arayuzune_gidemez(tmp_path, host) -> None:
    (tmp_path / "baglanti.json").write_text(json.dumps({"port": 4321}), encoding="utf-8")
    t, _, isl = _tarayici(tmp_path, "http://127.0.0.1:5000/")
    assert "kendi arayuzu" in isl["tarayici_git"](f"http://{host}:4321/")["hata"]
    assert t.gidilen == []
    assert t.yasak("http://127.0.0.1:4321/#x") and not t.yasak("http://127.0.0.1:5000/")
    isl["tarayici_git"]("http://localhost:5000/")  # kullanicinin gelistirme sunucusu acik kalir
    assert t.gidilen == ["http://localhost:5000/"]


def test_yonlendirmeyle_gelinen_kairo_sayfasi_kapatilir(tmp_path) -> None:
    class Sayfa:
        url = "http://127.0.0.1:4321/"

        def is_closed(self) -> bool:
            return False

        def goto(self, u: str) -> None:
            self.url = u

    t = tr.Tarayici(tmp_path)
    t._sayfa = Sayfa()
    t.yasak = lambda u: ":4321" in u
    with pytest.raises(UygulamaHatasi, match="kendi arayuzu"):
        t._ac()
    assert t._sayfa.url == "about:blank"


def test_masaustu_kairo_penceresini_kontrol_etmez(monkeypatch) -> None:
    m = ms.Masaustu(lambda: ["*"])
    pencere = lambda pid: type("E", (), {"CurrentProcessId": pid})()  # noqa: E731
    monkeypatch.setattr(ms, "_exe_adi", lambda pid: "python.exe")
    assert m._izinli_mi(pencere(1)) == "python.exe"
    assert m._izinli_mi(pencere(os.getpid())) == ""
    monkeypatch.setattr(ms, "_exe_adi", lambda pid: "kairo.exe")
    assert m._izinli_mi(pencere(1)) == ""


def test_kairo_veri_dosyalari_ajana_kapali(tmp_path) -> None:
    veri = tmp_path / "Kairo" / "data"
    (veri / "worktrees" / "x").mkdir(parents=True)
    PolitikaMotoru(veri)
    k = KokKapsami([tmp_path])
    for ad in ("baglanti.json", "onaylar.json", "harcamalar.sqlite3", "ayarlar.json.bozuk-1"):
        with pytest.raises(YetkiYok):
            k.coz(str(veri / ad))
    k.coz(str(veri / "worktrees" / "x" / "package.json"))  # ajanin calisma kopyasi acik
    k.coz(str(tmp_path / "ayarlar.json"))  # baska projedeki ayni ad acik


# ------------------------------------------------- onay ayni elemana baglidir


def test_onaydan_sonra_degisen_dugmeye_basilmaz(tmp_path) -> None:
    t, p, isl = _tarayici(tmp_path, "https://magaza.ornek/")
    r = isl["tarayici_tikla"]("e1")
    p.onaylar.karar_ver(r["onay"]["id"], True)
    t.ad = "Hesabi sil"  # ayni ref artik baska dugme
    assert isl["tarayici_tikla"]("e1")["karar"] == "onay_bekliyor" and t.tiklanan == []
    t.ad = "Kaydet"
    assert isl["tarayici_tikla"]("e1") == {"tamam": True}


def test_masaustu_onayi_elemanin_adini_icerir(tmp_path) -> None:
    class M:
        def eleman_bilgisi(self, ref):
            return {"program": "x.exe", "baslik": "B", "ad": "Hesabi sil", "tur": "dugme"}

        def eylem(self, *_a):
            return {}

    komutlar: list[str] = []
    isl = ms.isleyiciler(M(), lambda arac, ozet, komut: komutlar.append(komut), tmp_path)
    isl["masaustu_tikla"]("m1_1")
    assert "Hesabi sil" in komutlar[0]


# ------------------------------------------------- tehlikeli komutlar


def _tam(tmp_path: Path, **istek) -> Karar:
    m = PolitikaMotoru(tmp_path)
    m.tam_yetki = lambda: True
    alan = CalismaAlani(id="a" * 12, kokler=[str(tmp_path)], mod=Mod.onayli, guven=Guven.sinirli)
    return m.degerlendir(Istek(**istek), alan).karar


@pytest.mark.parametrize(
    "komut",
    [
        "rm -rf ~/", "rm -rf $HOME", 'rm -rf "$HOME/"', "rm -rf /*", "rm -r -f /", "rm -fr ~",
        "rm --recursive --force /", "rm -rf --no-preserve-root /", "rm -rf C:/Users",
        "cd x && rm -rf ~/ && ls", "rmdir /s /q C:\\", "rd /q /s C:\\Users\\umut",
        "Remove-Item C:\\ -Recurse -Force", "Remove-Item -Recurse -Force $env:USERPROFILE",
        "ri -r -fo C:\\Windows", "del /s /q C:\\*", "git push origin +main", "git push -f",
        "git -C x push --force origin main", "git push --mirror yedek",
    ],
)  # fmt: skip
def test_tam_yetkide_genis_silme_sorulur(tmp_path, komut) -> None:
    assert _tam(tmp_path, arac="t", yan_etki=YanEtki.komut, komut=komut) is Karar.sor


@pytest.mark.parametrize(
    "komut",
    [
        "rm -rf node_modules", "rm -rf ./dist", "rm -rf C:/Users/umut/proje/dist", "rm a.txt",
        "rm -rf /tmp/kairo-test", "rmdir /s /q build", "Remove-Item -Recurse dist",
        "git push origin main", "git push -u origin fix/a+b", "ls C:\\",
    ],
)  # fmt: skip
def test_tam_yetkide_olagan_komut_sorulmaz(tmp_path, komut) -> None:
    assert _tam(tmp_path, arac="t", yan_etki=YanEtki.komut, komut=komut) is Karar.izin


@pytest.mark.parametrize(
    "arac", ["mail__sendEmail", "x__deleteRepo", "createPayment", "HTTPDelete"]
)
def test_camelcase_mcp_araci_eylem_turune_girer(tmp_path, arac) -> None:
    assert _tam(tmp_path, arac=arac, yan_etki=YanEtki.dis) is Karar.sor


# ------------------------------------------------- git uzerinden gizli dosya


@pytest.mark.parametrize(
    "komut",
    [
        "git diff --no-index /dev/null .env", "git diff --no-ind a b", "git diff --output=x.txt",
        "git log -p --ext-diff", "git show --textconv HEAD", "git show HEAD:.env",
        "git diff -- .env", "git log -p -- 'config/.env.local'",
        # izlenen .env'i adi gecmeden basanlar
        "git diff", "git diff HEAD~1", "git show", "git show HEAD", "git log -p", "git log -u -3",
        "git status -v", "git show :/duzelt", "git show HEAD:a.py HEAD", "git diff --stat -p",
        "git show 'HEAD^{/a:b}'", "git diff -- ':(glob)**/*'", "git show HEAD:./.env",
        "git show --stat HEAD:.env", "git show -s 'HEAD:.env'", "git status --porcelain=v2",
        "git show --stat 1a2b3c4d", "git show --stat '1a2b3c4d^{}'",
    ],
)  # fmt: skip
def test_git_okuma_komutu_gizli_dosyaya_acilmaz(komut) -> None:
    assert not gelistirici_komutu_mu(komut)


@pytest.mark.parametrize(
    "komut",
    [
        "git log --oneline -5",
        "git diff --stat",
        "git show HEAD:a.py",
        "git status -s",
        "git log --since=2.days --author umut",
        "git diff --name-only main",
        "git show --stat HEAD",
        "git log --stat -1 1a2b3c4d",
    ],
)
def test_olagan_git_okumasi_onaysiz_kalir(komut) -> None:
    assert gelistirici_komutu_mu(komut)


def test_git_diff_izlenen_env_icerigini_gostermez(tmp_path) -> None:
    _git(tmp_path, "init")
    for ad in (".env", "a.py"):
        (tmp_path / ad).write_text("eski\n", encoding="utf-8")
    _git(tmp_path, "add", "-f", ".")
    _git(tmp_path, "commit", "-m", "ilk")
    (tmp_path / ".env").write_text("SIFRE=cok-gizli\n", encoding="utf-8")
    (tmp_path / "a.py").write_text("yeni\n", encoding="utf-8")
    d = GitAraclari(KokKapsami([tmp_path])).git_diff()
    assert "yeni" in d["diff"] and "cok-gizli" not in d["diff"]
    assert d["gizlenen"] == [".env"]


def test_worktree_kum_gecici_klasorunu_birlestirmez(tmp_path) -> None:
    proje = tmp_path / "p"
    proje.mkdir()
    _git(proje, "init")
    (proje / "a.py").write_text("1\n", encoding="utf-8")
    _git(proje, "add", ".")
    _git(proje, "commit", "-m", "ilk")
    yol, dal = wt.olustur(proje, tmp_path / "wt", "r1")
    (yol / "a.py").write_text("2\n", encoding="utf-8")
    (yol / ".kairo-kum-tmp").mkdir()
    (yol / ".kairo-kum-tmp" / "cop.txt").write_text("x", encoding="utf-8")
    assert wt.entegre_et(proje, yol, dal, "is")["dosyalar"] == ["a.py"]


# ------------------------------------------------- hook, plugin


def _hook(tmp_path: Path, olay: str, cikti: dict) -> HookDeposu:
    b = tmp_path / "h.py"
    b.write_text(f"print({json.dumps(cikti)!r})", encoding="utf-8")
    d = HookDeposu(tmp_path)
    d.ek_kaynak = lambda: [{"id": "p1", "ad": "k", "olay": olay, "tur": "guvenlik",
                            "bicim": "claude", "kaynak": "plugin:x",
                            "komut": f'"{sys.executable}" "{b}"'}]  # fmt: skip
    return d


@pytest.mark.parametrize(
    ("olay", "cikti"),
    [
        ("pre_tool", {"hookSpecificOutput": {"permissionDecision": "deny",
                                             "permissionDecisionReason": "yasak"}}),
        ("pre_tool", {"decision": "block", "reason": "yasak"}),
        ("prompt", {"decision": "block", "reason": "yasak"}),
    ],
)  # fmt: skip
def test_claude_hook_json_reddi_engeller(tmp_path, olay, cikti) -> None:
    s = _hook(tmp_path, olay, cikti).tetikle(olay, {}, arac="x")
    assert not s.izin and "yasak" in s.neden


def test_claude_hook_izin_ve_stop_block_engellemez(tmp_path) -> None:
    izin = {"hookSpecificOutput": {"permissionDecision": "allow"}}
    assert _hook(tmp_path, "pre_tool", izin).tetikle("pre_tool", {}, arac="x").izin
    # Claude'da Stop icin "block" = calismaya devam et; islem reddi degildir
    assert _hook(tmp_path, "run_bitis", {"decision": "block"}).tetikle("run_bitis", {}).izin


def test_guncellenen_plugin_hook_ve_mcp_yeniden_onay_ister(tmp_path) -> None:
    d = PluginDeposu(tmp_path / "veri")
    ad = "rapor-paketi"
    d.kur(d.karantinaya_al(str(plugin(tmp_path, "1.0.0")))["karantina"])
    d.bilesen_ac(ad, "hooks", True)
    p = d.kur(d.karantinaya_al(str(tmp_path / "kaynak-1.0.0"))["karantina"])
    assert p["hooks_acik"] and not p["yeniden_onay"]  # ayni icerik: onay gecerli
    p = d.kur(d.karantinaya_al(str(plugin(tmp_path, "2.0.0", "Baska kod.")))["karantina"])
    assert not p["hooks_acik"] and p["yeniden_onay"] == ["hooks"]
    assert d.bilesen_ac(ad, "hooks", True)["yeniden_onay"] == []
    assert not d.geri_al(ad)["hooks_acik"]


# ------------------------------------------------- web: DNS yeniden baglama


def test_cgnat_ve_ozel_adresler_yerel_sayilir() -> None:
    for ip in ("100.64.0.1", "10.0.0.1", "169.254.169.254", "::1", "::ffff:127.0.0.1"):
        assert web.yerel_hedef_mi(ip), ip
    assert not web.yerel_hedef_mi("93.184.216.34")


def test_web_denetlenen_ip_ile_baglanir(monkeypatch) -> None:
    cevaplar = [["93.184.216.34"], ["127.0.0.1"]]  # ikinci sorguda DNS yerel adrese doner
    monkeypatch.setattr(
        web.socket, "getaddrinfo", lambda *_a: [(0, 0, 0, "", (ip, 0)) for ip in cevaplar.pop(0)]
    )
    hedef, ek = web.sabit_istek("https://site.ornek:8443/a?b=1")
    assert hedef == "https://93.184.216.34:8443/a?b=1"
    assert ek["headers"]["Host"] == "site.ornek:8443"
    assert ek["extensions"] == {"sni_hostname": "site.ornek"}
    with pytest.raises(ValueError, match="Yerel/ozel"):
        web.sabit_istek("https://site.ornek/")


# ------------------------------------------------- cozulemeyen sirlar


def test_cozulemeyen_sir_yazmada_silinmez(tmp_path) -> None:
    SirKasasi(tmp_path).ekle("eski-anahtar-1234", "ESKI")
    ham = json.loads((tmp_path / "sirlar.json").read_text(encoding="utf-8"))
    ham["BASKA_PC"] = "Y296dWxlbWV6\u00e7"  # base64 bile degil: coz() hata verir
    (tmp_path / "sirlar.json").write_text(json.dumps(ham), encoding="utf-8")
    k = SirKasasi(tmp_path)
    k.ekle("yeni-anahtar-5678", "YENI")
    son = json.loads((tmp_path / "sirlar.json").read_text(encoding="utf-8"))
    assert son["BASKA_PC"] == ham["BASKA_PC"] and set(son) == {"ESKI", "BASKA_PC", "YENI"}


def test_cozulemeyen_webhook_sirri_bos_imzayi_kabul_etmez(tmp_path, monkeypatch) -> None:
    d = WebhookDeposu(tmp_path)
    w = d.ekle({"ad": "w", "hedef": "h"})
    onceki = json.loads(d.yol.read_text(encoding="utf-8"))["webhooklar"][0]["sir"]
    with monkeypatch.context() as m:
        m.setattr(dpapi, "coz", lambda _s: (_ for _ in ()).throw(OSError("DPAPI")))
        z = str(int(datetime.now().timestamp()))
        b = {"x-yas-zaman": z, "x-yas-teslim": "t" * 8, "x-yas-imza": imza("", z, "t" * 8, b"x")}
        with pytest.raises(WebhookHatasi, match="imza"):
            d.dogrula(w.id, b, b"x")
        d.kaydet(d.getir(w.id))
    assert json.loads(d.yol.read_text(encoding="utf-8"))["webhooklar"][0]["sir"] == onceki
