"""AgentRunner hafif baglam profili testleri."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from app.agent.runner import SISTEM_HAFIF, AgentRunner, RunDeposu, RunDurum
from app.agent.takim import TakimPanosu
from app.agent.yetenek import yerel_yetenek


class _SahteLLM:
    def __init__(self) -> None:
        self.son_mesajlar: list[dict] = []
        self.son_araclar: list[dict] = []

    async def sohbet(self, mesajlar, *, tools=None, araclar=None, **_kw):
        self.son_mesajlar = mesajlar
        self.son_araclar = tools or araclar or []
        return {
            "finish_reason": "tool_calls",
            "message": {
                "role": "assistant",
                "content": "Tamamlandi.",
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {
                            "name": "gorevi_bitir",
                            "arguments": '{"ozet": "Hafif profilde tamamlandi."}',
                        },
                    }
                ],
            },
        }


@pytest.mark.asyncio
async def test_runner_hafif_profil_takim_ve_alt_ajan_semalarini_dusurur(tmp_path: Path):
    llm = _SahteLLM()

    @asynccontextmanager
    async def _llm_ctx(_model=None):
        yield llm

    runner = AgentRunner(
        RunDeposu(tmp_path),
        lambda _hedef: ("Kisa temel talimat.", [], {}),
        _llm_ctx,
        yetenek=lambda: yerel_yetenek("gemma4-e4b", 16384),
        hafiza=lambda _pid="": "H" * 3000,
    )
    runner.takim = TakimPanosu(tmp_path)
    runner.ajan_profilleri = lambda _run: {f"p{i}": {"aciklama": "A" * 120} for i in range(20)}
    runner.hafif_profil = lambda _run: True

    run = await runner.baslat("selam")
    if gorev := runner._gorevler.get(run.id):
        await gorev
    son = runner.depo.getir(run.id)

    assert son.durum in (RunDurum.basarili, RunDurum.dogrulanmadi)
    assert "Baglam" not in (son.hata or "")
    assert son.baglam["dolu_yuzde"] < 30
    adlar = {a["function"]["name"] for a in llm.son_araclar}
    assert "alt_ajan_baslat" not in adlar
    assert "takim_gorev_ekle" not in adlar
    assert "gorevi_bitir" in adlar
    sistem = llm.son_mesajlar[0]["content"]
    assert SISTEM_HAFIF in sistem
    assert len(sistem) < 2500
