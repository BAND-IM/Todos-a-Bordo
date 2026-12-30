"""Consulta -> normalização -> API, com um Datasphere falso e valores conferidos à mão.

Cenário (22/10/2026, dia útil 15 de 21; 14 fechados; ritmo esperado 67%):
  rota 111 (G1, SV.G1.1): clientes 1 e 2   | rota 112 (G1, SV.G1.2): cliente 3
  cliente 9 está numa rota eventual (EV5), gerência comercial G1
  Cervejas  111: META_VOLUME 100; META_NEG cli 1 = 40 até ontem + 20 de hoje em diante; cli 2 = 30 + 10
              faturado: cli 1 = 50 Acertado + 10 Cancelada (fora); cli 2 = 20 Em Aberto
              pedidos de hoje: cli 1 = 3 (Inc. e Exp.), cli 2 = 4 (Cancelado, fora); meta do dia 4
  Cervejas  112: META_VOLUME 40, sem META_NEG; faturado cli 3 = 15
  Sol Premiun 111: META_VOLUME 50, nada faturado
  Heineken 111: sem META_VOLUME, META_NEG cli 1 = 30, faturado cli 1 = 12 -> meta 0 (como o SAC)
  EV5 (cliente 9): faturado Cervejas 5 -> entra só no total da G1
"""
import sys
import unittest
from unittest import mock
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gerador import api, fontes, validacao  # noqa: E402
from gerador import mapeamento as M  # noqa: E402
from tests.falso import ConsultaFalsa, rota_da_api  # noqa: E402

AGORA = datetime(2026, 10, 22, 10, 0)


def _fato(rota, pv, ag, fonte="Basis", data="2026-10-10", gc_com="Gc. G1", **medidas):
    return {"ANOMES_REF": "202610", "CD_ROTA_Clien": rota, "DS_GC_AGRUPADA_ATUAL_Clien": "Gc. G1",
            "DS_GERENCIA_COMERCIAL_AT_Clien": gc_com, "CD_CLIENTE": str(pv), "DS_AGRUPADOR_Agrupador_Prod": ag,
            "DATA_MOVIMENTO": data, "FONTE": fonte, "SITUACAO_Pedido": medidas.pop("situacao", "Inc. e Exp."),
            "NF_STATUS_Nota_Fiscal": medidas.pop("nf", "Acertado"),
            "ANOMES_REF_Chave_Meta_SAP": None, "CD_ROTA_Chave_Meta_SAP": medidas.pop("rota_meta", None),
            "AGRUPADOR_PRODU_Chave_Meta_SAP": None, **medidas}


def _meta(rota, ag, valor, anomes="202610"):
    return {"ANOMES_REF": anomes, "ANOMES_REF_Chave_Meta_SAP": anomes, "CD_ROTA_Chave_Meta_SAP": rota,
            "AGRUPADOR_PRODU_Chave_Meta_SAP": ag, "META_VOLUME_Chave_Meta_SAP": valor}


def _cliente(pv, rota, sv):
    return {"CD_ROTA": rota, "CD_CLIENTE": str(pv), "NM_NOME_FANTASIA": f"Cliente {pv}", "DS_SEGMENTO": "Boteco",
            "DS_GC_AGRUPADA_ATUAL": "Gc. G1", "DS_SUPERVISOR_ATUAL": sv, "DS_NOME_SUPERVISOR_ATUAL": f"Nome {sv}",
            "DS_VENDEDOR_ATUAL": f"Vend {rota}", "QUANTIDADE": 1, "FL_CORRENTE": "S", "STATUS_CLIENTE": "Ativo"}


def cenario() -> ConsultaFalsa:
    neg = lambda pv, data, v: _fato("111", pv, "Cervejas", fonte="Meta NEG", data=data, situacao="Meta NEG",  # noqa: E731
                                    nf="Meta Neg", rota_meta="111", META_NEG=v)
    meta = [
        _meta("111", "Cervejas", 100), _meta("111", "Sol Premiun", 50), _meta("112", "Cervejas", 40),
        _meta("999", "Sucos", 999),   # agrupador fora da API: ignorado
    ]
    fatos = [
        neg(1, "2026-10-10", 40), neg(1, "2026-10-22", 10), neg(1, "2026-10-28", 10),
        neg(2, "2026-10-15", 30), neg(2, "2026-10-23", 10),
        _fato("111", 1, "Cervejas", FX_VOL_PADRAO_FAT=50),
        _fato("111", 1, "Cervejas", nf="Cancelada", FX_VOL_PADRAO_FAT=10),
        _fato("111", 2, "Cervejas", nf="Em Aberto", FX_VOL_PADRAO_FAT=20),
        _fato("112", 3, "Cervejas", FX_VOL_PADRAO_FAT=15),
        _fato("112", 3, "CERVEJAS", FX_VOL_PADRAO_FAT=99),   # grafia diferente: o $filter é exato, fica fora
        _fato("EV5", 9, "Cervejas", FX_VOL_PADRAO_FAT=5),
        _fato("111", 1, "Cervejas", fonte="WF Online", data="2026-10-22", FX_VOL_PADRAO_WF_ONLINE=3),
        _fato("111", 2, "Cervejas", fonte="WF Online", data="2026-10-22", situacao="Cancelado", FX_VOL_PADRAO_WF_ONLINE=4),
        _fato("111", 1, "Cervejas", fonte="Meta NEG", data="2026-10-22", rota_meta="111", META_RECUPERAVEL_ROTA=4),
        _fato("111", 1, "Sucos", FX_VOL_PADRAO_FAT=500),                 # fora da API
        _fato("111", 1, "Heineken", fonte="Meta NEG", data="2026-10-12", situacao="Meta NEG",
              nf="Meta Neg", rota_meta="111", META_NEG=30),                  # sem META_VOLUME
        _fato("111", 1, "Heineken", FX_VOL_PADRAO_FAT=12),
    ]
    base = [_cliente(1, "111", "Sv. G1.1"), _cliente(2, "111", "Sv. G1.1"), _cliente(3, "112", "Sv. G1. 2"),
            _cliente(9, "EV5", "Sv. G1.1")]
    cal = [{"DATA": "2026-10-22", "NO_DIAS_UTEIS_MES": 21, "NO_DIA_UTIL": 15, "NO_DIAS_UTEIS_RESTANTES": 7}]
    return ConsultaFalsa({M.OBJ_META: meta + fatos, M.OBJ_BASE_CLIENTE: base, M.OBJ_CALENDARIO: cal},
                         tipos={M.OBJ_META: {"DATA_MOVIMENTO": "Edm.Date"}})


class TestCenario(unittest.TestCase):
    """Mês ANTES do corte de M.REAL_PELA_META_DESDE: Real e Online pela chave do FATURAMENTO.

    A constante é fixada aqui (em vez de depender do valor publicado) porque o que este cenário fixa é o
    mecanismo — "antes do corte vale a chave do faturamento" —, não o mês em que o corte está hoje.
    """
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(M, "REAL_PELA_META_DESDE", "202611"):
            cls.dados = fontes.carregar(cenario(), AGORA)
        cls.api = api.montar(cls.dados)

    def test_calendario(self):
        cal = self.api["v1/index.json"]["calendario"]
        self.assertEqual((cal["dias_uteis_mes"], cal["dia_util_hoje"], cal["dias_uteis_fechados"]), (21, 15, 14))
        self.assertEqual(cal["ritmo_esperado_pct"], 67)
        self.assertFalse(self.api["v1/index.json"]["mes_referencia"]["fechamento"])

    def test_rota_111_cervejas(self):
        b = rota_da_api(self.api, "111")["produtos"]["cervejas"]
        self.assertEqual(b["meta"], 100.0)
        self.assertEqual(b["realizado"], 70.0)            # 50 + 20; a NF cancelada fica fora
        self.assertEqual(b["tendencia"], 100.0)           # 70 + 30 restante da META_NEG (direto)
        self.assertEqual(b["tendencia_pct"], 100)
        self.assertEqual(b["atingimento_pct"], 70)
        self.assertEqual(b["meta_dia"], 4.0)
        self.assertEqual(b["online_hoje"], 3.0)           # pedido cancelado fora
        self.assertEqual(b["status"], "no_ritmo")

    def test_rota_112_sem_curva(self):
        b = rota_da_api(self.api, "112")["produtos"]["cervejas"]
        self.assertEqual((b["meta"], b["realizado"]), (40.0, 15.0))
        self.assertEqual(b["tendencia"], round(15 + 40 * 7 / 21, 1))   # restante por dias úteis
        self.assertEqual(b["status"], "abaixo_do_ritmo")

    def test_sol_sem_venda(self):
        b = rota_da_api(self.api, "111")["produtos"]["sol"]
        self.assertEqual((b["meta"], b["realizado"], b["atingimento_pct"]), (50.0, 0.0, 0))

    def test_produto_sem_meta(self):
        self.assertEqual(rota_da_api(self.api, "111")["produtos"]["eisenbahn"]["status"], "sem_meta")

    def test_heineken_sem_meta_volume_fica_com_meta_zero(self):
        b = rota_da_api(self.api, "111")["produtos"]["heineken"]
        self.assertEqual((b["meta"], b["realizado"], b["status"]), (0.0, 12.0, "sem_meta"))   # não usa a META_NEG (30)
        self.assertFalse(any("Vol. Heineken TT" in a for a in self.dados.avisos))

    def test_supervisao_com_espaco_no_codigo(self):
        rota = rota_da_api(self.api, "112")
        self.assertEqual((rota["supervisao"], rota["gerencia"]), ("SV.G1.2", "G1"))

    def test_gerencia_soma_rotas_e_eventuais(self):
        g = self.api["v1/gerencias/G1.json"]
        b = g["produtos"]["cervejas"]
        self.assertEqual(b["meta"], 140.0)                # 100 + 40 (+ 0 da rota eventual)
        self.assertEqual(b["realizado"], 90.0)            # 70 + 15 + 5 do cliente em EV5
        tipos = {r["id"]: r["tipo"] for r in g["rotas"]}
        self.assertEqual(tipos, {"111": "normal", "112": "normal", "G1-EV": "eventual"})
        sv1 = next(s for s in g["supervisoes"] if s["id"] == "SV.G1.1")
        self.assertEqual(sv1["produtos"]["cervejas"]["realizado"], 70.0)

    def test_empresa_igual_soma_das_gerencias(self):
        r = self.api["v1/resumo.json"]
        for k in M.IDS_PRODUTOS:
            soma = sum(g["produtos"][k]["realizado"] or 0 for g in r["gerencias"])
            self.assertAlmostEqual(r["empresa"]["produtos"][k]["realizado"] or 0, soma, places=1)

    def test_validacao_passa_com_aviso_dos_produtos_sem_meta(self):
        erros, avisos = validacao.validar(self.api)
        self.assertEqual(erros, [])
        self.assertTrue(any("Vol. Eisenbahn TT" in a for a in avisos))

    def test_consultas_so_com_agrupadores_da_api(self):
        cons = cenario()
        fontes.carregar(cons, AGORA)
        for objeto, _, filtro in cons.chamadas:
            if objeto == M.OBJ_META and filtro:
                self.assertNotIn("Sucos", filtro)

    def test_nome_do_cliente_nunca_e_consultado(self):
        cons = cenario()
        fontes.carregar(cons, AGORA)
        self.assertFalse([sel for _, sel, _ in cons.chamadas if "NM_NOME_FANTASIA" in sel])


class TestFechamento(unittest.TestCase):
    def test_primeiro_dia_util_mostra_mes_anterior(self):
        cons = cenario()
        cons.dados[M.OBJ_CALENDARIO] = [
            {"DATA": "2026-09-30", "NO_DIAS_UTEIS_MES": 22, "NO_DIA_UTIL": 22, "NO_DIAS_UTEIS_RESTANTES": 0},
            {"DATA": "2026-10-01", "NO_DIAS_UTEIS_MES": 21, "NO_DIA_UTIL": 1, "NO_DIAS_UTEIS_RESTANTES": 21}]
        for l in cons.dados[M.OBJ_META]:   # dados de setembro
            l["ANOMES_REF"] = "202609"
            if l.get("ANOMES_REF_Chave_Meta_SAP"):
                l["ANOMES_REF_Chave_Meta_SAP"] = "202609"
        a = api.montar(fontes.carregar(cons, datetime(2026, 10, 1, 9, 0)))
        idx = a["v1/index.json"]
        self.assertEqual(idx["mes_referencia"], {"anomes": "202609", "rotulo": "Setembro/26", "fechamento": True})
        b = rota_da_api(a, "111")["produtos"]["cervejas"]
        self.assertEqual((b["realizado"], b["tendencia"], b["meta_dia"], b["online_hoje"]), (70.0, None, None, None))
        self.assertEqual(b["status"], "abaixo_do_ritmo")   # 70% realizado no mês fechado


class TestAgrupadoresExtras(unittest.TestCase):
    """Também em outubro pela chave do faturamento (ver TestCenario): a constante é fixada no teste."""

    def setUp(self):
        self.corte = mock.patch.object(M, "REAL_PELA_META_DESDE", "202611")
        self.corte.start()

    def tearDown(self):
        self.corte.stop()
        M.incluir_agrupadores([])

    def test_extra_do_painel_entra_na_api(self):
        self.assertEqual(M.incluir_agrupadores([{"id": "agua", "nome": "Água", "agrupador": "Agua"}]), [])
        cons = cenario()
        cons.dados[M.OBJ_META] += [_meta("111", "Agua", 30), _fato("111", 1, "Agua", FX_VOL_PADRAO_FAT=12)]
        a = api.montar(fontes.carregar(cons, AGORA))
        b = rota_da_api(a, "111")["produtos"]["agua"]
        self.assertEqual((b["meta"], b["realizado"]), (30.0, 12.0))
        prod = {p["id"]: p for p in a["v1/index.json"]["produtos"]}
        self.assertEqual((prod["agua"]["nome"], prod["agua"]["agrupadores"], prod["agua"]["extra"]), ("Vol. Água", ["Agua"], True))
        self.assertTrue(prod["cervejas"]["extra"])   # como na API de origem
        ags = dict(a["v1/agrupadores.json"]["agrupadores"])   # todos os agrupadores com META_VOLUME, inclusive fora da API
        self.assertEqual((ags["Cervejas"], ags["Agua"], ags["Sucos"]), (140.0, 30.0, 999.0))


AGORA_NOV = datetime(2026, 11, 10, 10, 0)
SEM_CHAVE = {"mes_meta": "210012", "ag_meta": "--", "rota_meta": None}   # venda sem associação com a meta


def _fato_nov(rota, pv, ag, rota_meta, ag_meta=None, mes_meta="202611", data="2026-11-05", gc="Gc. G1", **medidas):
    """Linha de venda de novembro com a chave da meta (mês, agrupador e rota da meta)."""
    l = _fato(rota, pv, ag, data=data, rota_meta=rota_meta, **medidas)
    l.update({"ANOMES_REF": "202611", "ANOMES_REF_Chave_Meta_SAP": mes_meta, "DS_GC_AGRUPADA_ATUAL_Clien": gc,
              "AGRUPADOR_PRODU_Chave_Meta_SAP": ag if ag_meta is None else ag_meta})
    return l


def cenario_nov() -> ConsultaFalsa:
    """Novembro, Real pela chave da meta (como o SAC). Mesmas rotas do cenário de outubro:
      cli 1 (111): Cervejas 50 na meta da 111
      cli 3 (hoje na 112, veio da 111): Cervejas 8 na meta da 111 e 7 na meta da 112
      cli 9 (EV5): Cervejas 5 na meta da 112; Cervejas 2 sem chave de meta (fica fora)
      cli 4 (cliente de outra gerência, fora da base): Cervejas 1 na meta da 112
      cli 2 (111): Sol Premiun 6 sem chave de meta (fica fora); Eisenbahn 30 sem chave (Eisenbahn sem meta carregada)
      cli 1: Cervejas 4 na meta da rota 777, que não está na base (aviso)
      pedidos de hoje: cli 1 Cervejas 3 na meta da 111; cli 3 Cervejas 4 na meta da 112; cli 2 Cervejas 2 sem chave (fora)
    """
    meta = [_meta("111", "Cervejas", 100, "202611"), _meta("111", "Sol Premiun", 50, "202611"),
            _meta("112", "Cervejas", 40, "202611")]
    fatos = [
        _fato_nov("111", 1, "Cervejas", "111", FX_VOL_PADRAO_FAT=50),
        _fato_nov("112", 3, "Cervejas", "111", FX_VOL_PADRAO_FAT=8),
        _fato_nov("112", 3, "Cervejas", "112", FX_VOL_PADRAO_FAT=7),
        _fato_nov("EV5", 9, "Cervejas", "112", FX_VOL_PADRAO_FAT=5),
        _fato_nov("EV5", 9, "Cervejas", **SEM_CHAVE, FX_VOL_PADRAO_FAT=2),
        _fato_nov("X01", 4, "Cervejas", "112", gc="--", FX_VOL_PADRAO_FAT=1),
        _fato_nov("111", 2, "Sol Premiun", **SEM_CHAVE, FX_VOL_PADRAO_FAT=6),
        _fato_nov("111", 2, "Eisenbahn", **SEM_CHAVE, FX_VOL_PADRAO_FAT=30),
        _fato_nov("111", 1, "Cervejas", "777", FX_VOL_PADRAO_FAT=4),
        _fato_nov("111", 1, "Cervejas", "111", fonte="WF Online", data="2026-11-10", FX_VOL_PADRAO_WF_ONLINE=3),
        _fato_nov("112", 3, "Cervejas", "112", fonte="WF Online", data="2026-11-10", FX_VOL_PADRAO_WF_ONLINE=4),
        _fato_nov("111", 2, "Cervejas", **SEM_CHAVE, fonte="WF Online", data="2026-11-10", FX_VOL_PADRAO_WF_ONLINE=2),
        _fato_nov("111", 1, "Cervejas", "111", fonte="Meta NEG", situacao="Meta NEG", nf="Meta Neg", data="2026-11-03",
                  META_NEG=60),
        _fato_nov("111", 1, "Cervejas", "111", fonte="Meta NEG", data="2026-11-10", META_RECUPERAVEL_ROTA=4),
    ]
    base = [_cliente(1, "111", "Sv. G1.1"), _cliente(2, "111", "Sv. G1.1"), _cliente(3, "112", "Sv. G1. 2"),
            _cliente(9, "EV5", "Sv. G1.1")]
    cal = [{"DATA": "2026-11-10", "NO_DIAS_UTEIS_MES": 20, "NO_DIA_UTIL": 6, "NO_DIAS_UTEIS_RESTANTES": 15}]
    return ConsultaFalsa({M.OBJ_META: meta + fatos, M.OBJ_BASE_CLIENTE: base, M.OBJ_CALENDARIO: cal},
                         tipos={M.OBJ_META: {"DATA_MOVIMENTO": "Edm.Date"}})


class TestRealPelaChaveDaMeta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cons = cenario_nov()
        cls.dados = fontes.carregar(cls.cons, AGORA_NOV)
        cls.api = api.montar(cls.dados)

    def test_a_chave_vira_na_constante_qualquer_que_seja_ela(self):
        """O corte é a constante, não um mês escrito na lógica: o mecanismo vale para qualquer valor dela."""
        for desde, esperado in (("202611", [False, False, True, True]),
                                ("202610", [False, True, True, True]),
                                ("202701", [False, False, False, True])):
            with self.subTest(desde=desde), mock.patch.object(M, "REAL_PELA_META_DESDE", desde):
                self.assertEqual([M.real_pela_meta(m) for m in ("202609", "202610", "202611", "202701")], esperado)

    def test_o_corte_publicado_e_o_primeiro_mes_do_trimestre(self):
        """Decisão informada pela Karen em 16/11/2026: outubro passa a ser calculado como novembro."""
        self.assertEqual(M.REAL_PELA_META_DESDE, "202610")
        self.assertTrue(M.real_pela_meta("202610"))

    def test_real_vai_para_a_rota_da_meta(self):
        cervejas = lambda r: rota_da_api(self.api, r)["produtos"]["cervejas"]  # noqa: E731
        self.assertEqual(self.api["v1/index.json"]["mes_referencia"]["anomes"], "202611")
        self.assertEqual((cervejas("111")["meta"], cervejas("111")["realizado"]), (100.0, 58.0))   # 50 + 8 do cli 3
        self.assertEqual((cervejas("112")["meta"], cervejas("112")["realizado"]), (40.0, 13.0))    # 7 + 5 (EV5) + 1 (outra GC)

    def test_venda_sem_chave_de_meta_fica_fora(self):
        rota = rota_da_api(self.api, "111")["produtos"]
        self.assertEqual((rota["sol"]["meta"], rota["sol"]["realizado"]), (50.0, 0.0))
        self.assertEqual(rota["eisenbahn"]["status"], "sem_meta")
        self.assertFalse(rota["eisenbahn"]["realizado"])
        g = self.api["v1/gerencias/G1.json"]
        self.assertEqual(g["produtos"]["cervejas"]["realizado"], 71.0)   # 58 + 13; o 2 sem chave e o 4 da 777 ficam fora

    def test_sem_rota_eventual(self):
        tipos = {r["id"]: r["tipo"] for r in self.api["v1/gerencias/G1.json"]["rotas"]}
        self.assertEqual(tipos, {"111": "normal", "112": "normal"})

    def test_online_pela_rota_da_meta(self):
        cervejas = lambda r: rota_da_api(self.api, r)["produtos"]["cervejas"]["online_hoje"]  # noqa: E731
        self.assertEqual((cervejas("111"), cervejas("112")), (3.0, 4.0))   # o pedido sem chave de meta fica fora

    def test_aviso_da_rota_da_meta_fora_da_base(self):
        self.assertTrue(any("777 4.0" in a for a in self.dados.avisos), self.dados.avisos)
        self.assertNotIn("777", [r["id"] for r in self.api["v1/gerencias/G1.json"]["rotas"]])

    def test_consultas_pela_chave_da_meta(self):
        filtros = [f for objeto, sel, f in self.cons.chamadas if objeto == M.OBJ_META and M.ColMeta.NF_STATUS in sel]
        self.assertTrue(filtros)
        self.assertTrue(all("ANOMES_REF_Chave_Meta_SAP eq '202611'" in f for f in filtros))
        self.assertTrue(any("DS_GC_AGRUPADA_ATUAL_Clien ne 'Gc. G1'" in f for f in filtros))   # clientes de outra GC

    def test_validacao_passa(self):
        erros, _ = validacao.validar(self.api)
        self.assertEqual(erros, [])


if __name__ == "__main__":
    unittest.main()
