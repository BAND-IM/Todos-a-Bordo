"""
simulado.py — Dados FICTÍCIOS no mesmo formato dos reais (tipos.Dados), sem Datasphere.

Serve para os testes e para a pessoa do front trabalhar antes de as credenciais estarem configuradas:
    python scripts/gerar.py --simulado --forcar
Sempre gera o mesmo resultado para a mesma data (semente fixa).
Fechamento do mês como nos dados reais: até o fim do 1º dia útil (dias úteis locais) gera o mês anterior fechado;
a outra condição dos reais (gerência sem META_VOLUME do mês) não existe aqui.
"""
from __future__ import annotations

import random
from datetime import date, datetime

from . import calendario as calmod
from . import mapeamento as M
from . import modelo
from .tipos import Cliente, Dados, VolumeRota

# volume médio por cliente no mês, por produto (fictício)
_BASE = {"cervejas_600": 9.0, "cervejas": 40.0, "sol": 3.0, "eisenbahn": 14.0, "eisenbahn_est": 4.0, "heineken_600": 6.0,
         "eisenbahn_600": 5.0, "heineken": 12.0}


def gerar(agora: datetime, gerencias: tuple[str, ...] = ("G1", "G2", "AP"), ref: date | None = None) -> Dados:
    """Dados fictícios da rodada. Com `ref` (1º dia de um mês já encerrado), gera aquele mês como fechado — o
    equivalente simulado de fontes.carregar(..., ref=...), para regravar o snapshot de um mês em prévia."""
    rnd = random.Random(agora.date().toordinal())
    rnd_cob = random.Random(agora.date().toordinal() + 1)   # à parte: a cobertura não muda o volume simulado
    cal = calmod.calcular_local(agora.date())
    if ref is not None:
        cal = calmod.fechado(cal.hoje, ref, len(calmod.dias_uteis_do_mes(ref.year, ref.month)))
    elif calmod.em_fechamento(calmod.dia_util_hoje([], cal.hoje), metas_ok=True):
        ref = calmod.mes_anterior(cal.hoje)
        cal = calmod.fechado(cal.hoje, ref, len(calmod.dias_uteis_do_mes(ref.year, ref.month)))
    frac = cal.dia_ontem / cal.total_dias_uteis if cal.total_dias_uteis else 0.0
    clientes: list[Cliente] = []
    volume: dict = {}
    online: dict = {}
    cob_meta: dict = {}
    cob_cli: dict = {}
    cob_hoje: dict = {}
    pv = 1_000_000
    for gc in gerencias:
        for n_sv in range(1, rnd.randint(2, 3) + 1):
            sv = f"SV.{gc}.{n_sv}"
            nome_sv = f"SUPERVISOR {gc} {n_sv}"
            for n_rota in range(1, rnd.randint(3, 4) + 1):
                rota = f"{gc}{n_sv}{n_rota}"
                vendedor = f"VENDEDOR {rota}"
                desempenho = rnd.uniform(0.85, 1.35)   # rota boa ou fraca
                metas_rota = {k: 0.0 for k in M.IDS_PRODUTOS}
                reais_rota = {k: 0.0 for k in M.IDS_PRODUTOS}
                online[rota] = {k: 0.0 for k in M.IDS_PRODUTOS}
                cob_cli[rota], cob_hoje[rota] = {}, {}
                com_meta_cli = {k: 0 for k in M.IDS_PRODUTOS}
                for _ in range(rnd.randint(8, 14)):
                    pv += rnd.randint(1, 40)
                    clientes.append(Cliente(pv=pv, rota=rota, gc=gc, sv=sv, nome_sv=nome_sv, vendedor=vendedor))
                    for k in M.IDS_PRODUTOS:
                        if rnd.random() < 0.2:      # cliente que não tem meta deste produto
                            continue
                        meta = round(_BASE.get(k, 5.0) * rnd.uniform(0.5, 2.0), 1)   # 5.0: agrupador extra
                        real = round(meta * frac * desempenho * rnd.uniform(0.4, 1.5), 1)
                        metas_rota[k] += meta
                        reais_rota[k] += real
                        com_meta_cli[k] += 1
                        coberto = real > 0 and rnd_cob.random() < 0.3 + frac   # cobertura: cliente que comprou no mês
                        if coberto:
                            cob_cli[rota].setdefault(pv, set()).add(k)
                        if not cal.fechamento and rnd.random() < 0.15:
                            on = round(_BASE.get(k, 5.0) * rnd.uniform(0.2, 1.0), 1)
                            online[rota][k] += on
                            if not coberto:   # coberto hoje: pedido de quem ainda não estava coberto
                                cob_hoje[rota].setdefault(pv, set()).add(k)
                cob_meta[rota] = {k: float(round(n * rnd_cob.uniform(0.75, 0.95))) for k, n in com_meta_cli.items() if n}
                volume[rota] = {}
                for k in M.IDS_PRODUTOS:
                    meta = round(metas_rota[k] * rnd.uniform(0.98, 1.05), 1)   # META_VOLUME perto da soma dos clientes
                    _, rest, _ = modelo.meta_e_restante(meta, metas_rota[k], metas_rota[k] * (1 - frac),
                                                        cal.total_dias_uteis - cal.dia_ontem, cal.total_dias_uteis)
                    volume[rota][k] = VolumeRota(meta=meta, real=reais_rota[k],
                                                 neg_restante=None if cal.fechamento else rest,
                                                 meta_dia=None if cal.fechamento else round(meta / cal.total_dias_uteis, 1))
    return Dados(agora=agora, cal=cal, clientes=clientes, volume=volume,
                 online=None if cal.fechamento else online,
                 cobertura_meta=cob_meta, cobertura_cliente=cob_cli,
                 cobertura_hoje_cliente=None if cal.fechamento else cob_hoje,
                 avisos=["Dados SIMULADOS (fictícios): não use para decisões."], simulado=True)
