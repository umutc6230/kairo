"""Bilgisayar bilgisi: bos RAM, model dosyalari, disaridan acilmis llama-server'i durdurma ve
RAM tuketen kullanici uygulamalarini guvenle listeleme/kapatma."""

from __future__ import annotations

import csv
import ctypes
import io
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from app.exceptions import UygulamaHatasi
from app.services.yerel_llm import MODELLER

# Kritik Windows sistem surecleri, Kairo'nun kendisi ve yerel model motorlari asla kapatilmaz
KORUNAN_SURECLER = frozenset(
    {
        "system",
        "system idle process",
        "registry",
        "memory compression",
        "smss.exe",
        "csrss.exe",
        "wininit.exe",
        "services.exe",
        "lsass.exe",
        "lsaiso.exe",
        "svchost.exe",
        "dwm.exe",
        "explorer.exe",
        "winlogon.exe",
        "fontdrvhost.exe",
        "sihost.exe",
        "taskhostw.exe",
        "runtimebroker.exe",
        "searchhost.exe",
        "searchindexer.exe",
        "startmenuexperiencehost.exe",
        "shellexperiencehost.exe",
        "ctfmon.exe",
        "msmpeng.exe",
        "nissrv.exe",
        "securityhealthservice.exe",
        "securityhealthsystray.exe",
        "conhost.exe",
        "audiodg.exe",
        "spoolsv.exe",
        "wudfhost.exe",
        "dashost.exe",
        "dllhost.exe",
        "smartscreen.exe",
        "lockapp.exe",
        "textinputhost.exe",
        "widgets.exe",
        "widgetservice.exe",
        "msedgewebview2.exe",
        "applicationframehost.exe",
        "werfault.exe",
        "kairo.exe",
        "python.exe",
        "pythonw.exe",
        "llama-server.exe",
        "ollama.exe",
        "ollama app.exe",
    }
)

GECERLI_EXE = re.compile(r"^[A-Za-z0-9._ -]{1,120}\.exe$", re.I)

BILINEN_ADLAR = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "firefox.exe": "Firefox",
    "brave.exe": "Brave",
    "opera.exe": "Opera",
    "code.exe": "VS Code",
    "cursor.exe": "Cursor",
    "discord.exe": "Discord",
    "spotify.exe": "Spotify",
    "slack.exe": "Slack",
    "teams.exe": "Microsoft Teams",
    "ms-teams.exe": "Microsoft Teams",
    "steam.exe": "Steam",
    "steamwebhelper.exe": "Steam",
    "telegram.exe": "Telegram",
    "whatsapp.exe": "WhatsApp",
    "notion.exe": "Notion",
    "obsidian.exe": "Obsidian",
    "claude.exe": "Claude Desktop",
    "antigravity.exe": "Antigravity",
    "docker desktop.exe": "Docker Desktop",
    "vmmem": "WSL / Docker VM",
    "vmmemwsl": "WSL2 VM",
}


def bellek() -> dict:
    """Bos ve toplam fiziksel bellek (GB). Windows disinda bilinmez (None)."""
    if sys.platform != "win32":
        return {"bos_gb": None, "toplam_gb": None}

    class _Durum(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    durum = _Durum()
    durum.dwLength = ctypes.sizeof(_Durum)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(durum))
    gb = 1024**3
    return {
        "bos_gb": round(durum.ullAvailPhys / gb, 1),
        "toplam_gb": round(durum.ullTotalPhys / gb, 1),
        "sanal_bos_gb": round(durum.ullAvailPageFile / gb, 1),
    }


def _kb_ayristir(metin: str) -> int:
    rakam = re.sub(r"[^\d]", "", metin or "")
    return int(rakam) if rakam else 0


def _gorunen_ad(exe: str) -> str:
    k = exe.lower()
    if k in BILINEN_ADLAR:
        return BILINEN_ADLAR[k]
    return exe.removesuffix(".exe").removesuffix(".EXE")


def ram_kullanan_uygulamalar(limit: int = 8, min_mb: int = 40) -> list[dict]:
    """En cok RAM kullanan kapatilabilir kullanici uygulamalarini exe adina gore gruplar."""
    if sys.platform != "win32":
        return []
    kendi_pid = os.getpid()
    try:
        r = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if r.returncode != 0:
        return []

    gruplar: dict[str, dict] = {}
    for satir in csv.reader(io.StringIO(r.stdout)):
        if len(satir) < 5:
            continue
        ad = satir[0].strip()
        try:
            pid = int(satir[1].strip())
        except ValueError:
            continue
        if pid == kendi_pid:
            continue
        anahtar = ad.lower()
        if anahtar in KORUNAN_SURECLER or not GECERLI_EXE.fullmatch(ad):
            continue
        kb = _kb_ayristir(satir[4])
        if anahtar not in gruplar:
            gruplar[anahtar] = {
                "ad": ad,
                "gorunen_ad": _gorunen_ad(ad),
                "ram_kb": 0,
                "surec_sayisi": 0,
            }
        gruplar[anahtar]["ram_kb"] += kb
        gruplar[anahtar]["surec_sayisi"] += 1

    liste = []
    for g in gruplar.values():
        mb = round(g["ram_kb"] / 1024)
        if mb < min_mb:
            continue
        liste.append(
            {
                "ad": g["ad"],
                "gorunen_ad": g["gorunen_ad"],
                "ram_mb": mb,
                "ram_gb": round(mb / 1024, 2),
                "surec_sayisi": g["surec_sayisi"],
            }
        )
    liste.sort(key=lambda x: x["ram_mb"], reverse=True)
    return liste[: max(1, min(limit, 20))]


def _exe_dogrula(ad: str) -> str:
    temiz = (ad or "").strip()
    if not GECERLI_EXE.fullmatch(temiz) or temiz.lower() in KORUNAN_SURECLER:
        raise UygulamaHatasi("Bu sistem veya korunan uygulama sureci kapatilamaz.")
    return temiz


def uygulama_kapat(ad: str) -> bool:
    """Kullanicinin acikca sectigi, korunmayan bir uygulamayi (exe adina gore) kapatir."""
    temiz = _exe_dogrula(ad)
    if sys.platform != "win32":
        return False
    sonuc = subprocess.run(
        ["taskkill", "/IM", temiz, "/F", "/T"],
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=8,
    )
    if sonuc.returncode == 0:
        time.sleep(0.35)
    return sonuc.returncode == 0


def uygulamalari_kapat(adlar: list[str]) -> dict[str, list[str]]:
    """Secili birden fazla uygulamayi tek seferde dogrulayip kapatir."""
    benzersiz: list[str] = []
    gorulen: set[str] = set()
    for ad in adlar:
        temiz = _exe_dogrula(ad)
        k = temiz.lower()
        if k not in gorulen:
            gorulen.add(k)
            benzersiz.append(temiz)
    if not benzersiz:
        raise UygulamaHatasi("Kapatilacak uygulama secilmedi.")
    kapatilanlar: list[str] = []
    basarisizlar: list[str] = []
    if sys.platform != "win32":
        return {"kapatilanlar": kapatilanlar, "basarisizlar": benzersiz}
    for temiz in benzersiz:
        sonuc = subprocess.run(
            ["taskkill", "/IM", temiz, "/F", "/T"],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=8,
        )
        if sonuc.returncode == 0:
            kapatilanlar.append(temiz)
        else:
            basarisizlar.append(temiz)
    if kapatilanlar:
        time.sleep(0.35)
    return {"kapatilanlar": kapatilanlar, "basarisizlar": basarisizlar}


def model_dosyalari(dizin: Path) -> dict[str, dict]:
    sonuc = {}
    for anahtar, profil in MODELLER.items():
        sonuc[anahtar] = {
            "dosya_var": (dizin / "models" / profil.dosya).exists(),
            "mmproj_var": (dizin / "models" / profil.mmproj).exists(),
        }
    return sonuc


def motor_var(dizin: Path) -> bool:
    return (dizin / "llama.cpp" / "llama-server.exe").exists()


def llama_server_durdur() -> bool:
    """Kullanicinin acikca istegiyle, disaridan (bat ile) acilmis llama-server'i kapatir."""
    if sys.platform != "win32":
        return False
    sonuc = subprocess.run(
        ["taskkill", "/IM", "llama-server.exe", "/F"],
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return sonuc.returncode == 0
