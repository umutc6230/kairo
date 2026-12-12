"""Yerel sohbet anlık görüntüleri. Geri yükleme mevcut sohbetleri ezmez."""

import gzip
import json
import re
import uuid
from datetime import datetime
from threading import RLock

from app.exceptions import UygulamaHatasi
from app.services.oturumlar import Oturum

_kilit = RLock()


class Yedekler:
    def __init__(self, depo):
        self.depo = depo
        self.kok = depo.dizin.parent / "sohbet-yedekleri"

    def liste(self):
        with _kilit:
            return sorted(
                [
                    p.name
                    for p in self.kok.glob("*.json.gz")
                    if re.fullmatch(r"\d{8}-\d{6}-\d{6}\.json\.gz", p.name)
                    and p.is_file()
                    and not p.is_symlink()
                ],
                reverse=True,
            )

    def olustur(self, otomatik=False):
        with _kilit:
            simdi = datetime.now()
            if otomatik and any(x.startswith(simdi.strftime("%Y%m%d")) for x in self.liste()):
                return
            yollar = list(self.depo.dizin.glob("*.json"))
            if not yollar:
                return
            self.kok.mkdir(exist_ok=True)
            hedef = self.kok / simdi.strftime("%Y%m%d-%H%M%S-%f.json.gz")
            gecici = hedef.with_suffix(".tmp")
            try:
                with gzip.open(gecici, "wt", encoding="utf8") as f:
                    for p in yollar:
                        if not p.is_symlink() and re.fullmatch("[a-f0-9]{6,32}", p.stem):
                            f.write(self.depo.getir(p.stem).model_dump_json() + "\n")
                gecici.replace(hedef)
            finally:
                gecici.unlink(missing_ok=True)
            for ad in self.liste()[7:]:
                (self.kok / ad).unlink()

    def isle(self, ad, sil=False):
        with _kilit:
            if ad not in self.liste():
                raise UygulamaHatasi("Yedek bulunamadı.")
            yol = self.kok / ad
            if sil:
                yol.unlink()
                return 0
            try:
                with gzip.open(yol, "rt", encoding="utf8") as f:
                    sohbetler = [Oturum.model_validate(json.loads(x)) for x in f]
            except (ValueError, OSError, EOFError) as e:
                raise UygulamaHatasi("Yedek okunamadı.") from e
            kimlik = {o.id: uuid.uuid4().hex[:12] for o in sohbetler}
            for o in sohbetler:
                o.id = kimlik[o.id]
                o.ust = kimlik.get(o.ust, "")
                o.baslik = "[↶] " + o.baslik
                o.oneri_kararlari = {}
                o.ajan_runlari = []
                self.depo.kaydet(o)
            return len(sohbetler)
