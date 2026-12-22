"""Diff ekrani: gizli dosyanin icerigi gorunmez, adi soylenir (gercek tarayici)."""

import subprocess

from arayuz import CHROME_YOK, arayuz  # noqa: F401 - fixture

pytestmark = CHROME_YOK


def test_diff_gizlenen_dosyayi_adiyla_bildirir(arayuz) -> None:  # noqa: F811
    arayuz.proje("sohbet")
    kok = arayuz.tmp / "proje"

    def git(*a: str) -> None:
        kimlik = ("-c", "user.name=t", "-c", "user.email=t@t")
        subprocess.run(["git", "-C", str(kok), *kimlik, *a], check=True, capture_output=True)

    git("init")
    (kok / ".env").write_text("A=1\n", encoding="utf-8")
    git("add", "-f", ".")
    git("commit", "-m", "ilk")
    (kok / ".env").write_text("A=cok-gizli\n", encoding="utf-8")
    arayuz.s.evaluate("async () => (await import('/web/inceleme.js')).diffGoster()")
    arayuz.bekle(lambda: ".env" in arayuz.s.inner_text("body"))
    assert "cok-gizli" not in arayuz.s.inner_text("body")
