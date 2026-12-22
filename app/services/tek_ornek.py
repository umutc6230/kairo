"""Ayni veri klasorunu iki Kairo surecinin ayni anda sahiplenmesini onleyen dosya kilidi.

Kilit surec bitince (cokse de) isletim sistemince birakilir; elle temizlik gerekmez."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import IO


def sahiplen(veri_dizini: Path) -> IO[bytes] | None:
    """Kilidi alirsa acik dosyayi doner (acik kaldikca gecerli); baska surecteyse None."""
    veri_dizini.mkdir(parents=True, exist_ok=True)
    f = (veri_dizini / "kairo.kilit").open("a+b")
    try:
        if sys.platform == "win32":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f
