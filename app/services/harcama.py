"""İçerik saklamayan, sohbet ve görev silinmesinden bağımsız kullanım kaydı."""

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from app.exceptions import UygulamaHatasi


class Harcamalar:
    def __init__(self, dizin: Path, tur: str, getir):
        self.yol = dizin.parent / "harcamalar.sqlite3"
        with closing(self.baglan()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS kullanim (
                 kimlik TEXT PRIMARY KEY, gun TEXT, model TEXT, proje TEXT,
                 mikro INTEGER, veri TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS gunler ON kullanim(gun)")
            db.execute("CREATE TABLE IF NOT EXISTS aktarim (tur TEXT PRIMARY KEY)")
            if db.execute("SELECT 1 FROM aktarim WHERE tur=?", (tur,)).fetchone():
                return
            for p in dizin.glob("*.json"):
                if p.name.startswith("."):
                    continue
                try:
                    kayit = getir(p.stem)
                except (ValueError, OSError, LookupError, UygulamaHatasi):
                    continue
                if tur == "runs":
                    self.gorev(kayit)
                else:
                    self.sohbet(kayit)
            db.execute("INSERT OR IGNORE INTO aktarim VALUES (?)", (tur,))

    def baglan(self):
        return sqlite3.connect(self.yol, timeout=10)

    def yaz(self, satirlar):
        if not satirlar:
            return
        with closing(self.baglan()) as db, db:
            db.executemany(
                """INSERT INTO kullanim VALUES (?,?,?,?,?,?)
                ON CONFLICT(kimlik) DO UPDATE SET mikro=excluded.mikro,
                veri=excluded.veri, model=excluded.model
                WHERE excluded.mikro >= kullanim.mikro AND excluded.veri != kullanim.veri""",
                satirlar,
            )

    def gorev(self, r):
        # Alt ajan maliyeti zaten üst görevin kullanımına dahil.
        if r.parent:
            return
        k = r.kullanim
        self.yaz(
            [
                (
                    f"r:{r.id}:{r.deneme}",
                    (r.olusturma if r.deneme == 1 else r.guncelleme)[:10],
                    r.son_model or r.model,
                    r.proje_id,
                    round(k.maliyet_usd * 1_000_000),
                    k.model_dump_json(),
                )
            ]
        )

    def sohbet(self, o):
        satirlar = []
        for m in o.mesajlar:
            if m.rol != "asistan" or not m.istatistik:
                continue
            i = m.istatistik
            try:
                mikro = round(float(i.get("maliyet_usd") or 0) * 1_000_000)
                token = int(i.get("token") or 0) + int(i.get("prompt_token") or 0)
            except (ValueError, TypeError, OverflowError):
                continue
            if not mikro and not token:
                continue
            veri = dict(maliyet_usd=mikro / 1_000_000, token=token, model_cagrisi=1)
            satirlar.append(
                (
                    "m:" + m.id,
                    m.zaman[:10],
                    m.model or i.get("model", ""),
                    o.alan,
                    mikro,
                    json.dumps(veri),
                )
            )
        self.yaz(satirlar)

    def yan(self, model: str, proje: str, kullanim: dict | None):
        """Sohbet mesaji/gorev olmayan model cagrisi (ozet, oneri, review)."""
        k = kullanim or {}
        maliyet = float(k.get("cost") or 0)
        token = int(k.get("total_tokens") or 0)
        if maliyet or token:
            veri = dict(maliyet_usd=maliyet, token=token, model_cagrisi=1)
            self.yaz([(f"y:{uuid.uuid4().hex}", date.today().isoformat(), model, proje,
                       round(maliyet * 1_000_000), json.dumps(veri))])  # fmt: skip

    def bugun(self, sohbet=True):
        with closing(self.baglan()) as db:
            toplam = db.execute(
                "SELECT sum(mikro) FROM kullanim WHERE gun=? AND (? OR kimlik LIKE 'r:%')",
                (date.today().isoformat(), sohbet),
            ).fetchone()[0]
            return (toplam or 0) / 1_000_000

    def liste(self):
        with closing(self.baglan()) as db:
            for gun, model, proje, veri in db.execute("SELECT gun,model,proje,veri FROM kullanim"):
                yield SimpleNamespace(
                    olusturma=gun,
                    model=model,
                    proje_id=proje,
                    kullanim=SimpleNamespace(**json.loads(veri)),
                )
