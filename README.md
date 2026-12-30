# Todos a Bordo · API e painel

API de meta e realizado (volume e cobertura) dos 8 produtos de cerveja do incentivo Todos a Bordo e o painel que a lê,
nos níveis empresa, gerência, supervisão e rota. Os dados vêm do SAP Datasphere (OData) e o site é publicado no GitHub
Pages. Vigência: **janeiro a março/2027**.

- Painel: `https://band-im.github.io/Todos-a-Bordo/`
- API: `https://band-im.github.io/Todos-a-Bordo/api/v1/index.json` (contrato em [API.md](API.md))
- Regras do incentivo: [painel/docs/regras.md](painel/docs/regras.md)

A API reproduz a do Incentivo Q4: mesmos endereços, ids, campos, filtros e contas. Ficaram de fora os outros produtos,
as Missões Guiadas e todo dado de cliente. O gerador nem consulta o nome do cliente.

```
api/v1/      a API (gerada; não edite à mão)
backend/     gerador em Python: odata/ (cliente), gerador/ (consultas, contas, JSONs), scripts/, tests/
frontend/    index.html (painel, gerado por painel/scripts/build.py) e ajustes.json
painel/      fontes do painel: src/, data/segmentacao.json, docs/, tests/
```

## Configuração no GitHub (uma vez)

1. **Settings > Secrets and variables > Actions > Secrets**: cadastre `DATASPHERE_CLIENT_ID` e
   `DATASPHERE_CLIENT_SECRET`, os mesmos do Incentivo Q4. O GitHub não permite copiar um secret de outro repositório.
2. **Variables** (mesma tela): `DATASPHERE_TENANT_URL`, `DATASPHERE_TOKEN_URL`, `DATASPHERE_SPACE`, `DATASPHERE_ASSET`.
3. **Settings > Pages**: Source = "GitHub Actions".
4. **Actions > Atualizar dados (Datasphere) > Run workflow**, modo `real`, com "Carga completa" marcada.

Sem as credenciais, a rodada termina com um aviso e os dados não mudam.

O agendamento é a cada 15 minutos, de segunda a sábado, das 7h às 18h45 (Brasília). O GitHub atrasa ou pula execuções
agendadas; no Incentivo Q4, um robô externo dispara o workflow `atualizar-dados.yml`. Aponte-o também para este
repositório.

## Rotina

**Fechar um mês.** O mês encerrado fica em prévia, regravado a cada carga completa, até ser marcado como oficial. Depois
do flash de vendas, edite `frontend/ajustes.json`:

```json
"flashFechado": { "202701": { "fechado": true, "em": "2027-02-12T14:30" } }
```

A rodada seguinte sela o mês, e ele não muda mais. Marcado por engano: `python scripts/reabrir_fechado.py --help`.

**Trocar a segmentação das rotas.** Edite `painel/data/segmentacao.json` (Full, Barracuda ou Segmentada) e refaça o painel.

**Trocar a vigência.** `ano` e `meses` em `painel/src/adapter.js` (`CONFIG`); refaça o painel. `PRIMEIRO_MES`, em
`backend/gerador/mapeamento.py`, é o primeiro mês que a API guarda como fechado.

**Refazer o painel.** `python painel/scripts/build.py`, e faça commit do `frontend/index.html` junto.

**Incluir um produto.** `PRODUTOS_FIXOS` em `backend/gerador/mapeamento.py`. O agrupador tem de ter a grafia exata do
Datasphere: confira com `python scripts/descobrir_produtos.py`.

## Rodar localmente

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env                                    # preencha; só para dados reais
python scripts/gerar.py --forcar                        # dados reais em ../api/v1
python scripts/gerar.py --simulado --forcar --saida saida/sim   # dados fictícios, fora da pasta publicada
python scripts/servir.py                                # http://localhost:8000
python -m unittest discover -s tests -t .               # testes do gerador
cd ../painel && node --test tests/*.test.js             # testes do painel
```

## Segurança

Nunca versione `backend/.env`. O repositório é público: nenhum arquivo publicado traz código ou nome de cliente, e
`backend/tests/test_regras.py` confere isso. Os arquivos de gerência trazem o nome de vendedores e supervisores, como
na API de origem.
