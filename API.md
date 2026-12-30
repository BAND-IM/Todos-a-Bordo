# API do Todos a Bordo (v1)

Arquivos JSON estáticos, publicados no mesmo site do painel. Mesmos endereços e campos da API do Incentivo Q4.

```js
const BASE = "./api/v1/";
const index = await fetch(BASE + "index.json", { cache: "no-cache" }).then(r => r.json());
```

| Arquivo | Conteúdo |
|---|---|
| `index.json` | Data/hora, mês de referência, calendário, produtos, gerências, meses fechados e avisos. Leia primeiro. |
| `resumo.json` | Total da empresa e de cada gerência, por produto. |
| `gerencias/{GC}.json` | Uma gerência: total, supervisões e rotas, por produto. `{GC}` vem de `index.json` → `gerencias[].id`. |
| `agrupadores.json` | Todos os agrupadores com META_VOLUME no mês (`[nome, meta]`), com a grafia do Datasphere. |
| `fechado/{AAAAMM}.json` | Um mês fechado, em prévia ou oficial. A lista está em `index.json` → `fechados`. |

**Diferenças para a API do Incentivo Q4:** não existem `rotas/{ROTA}.json`, `busca.json` nem `missoes.json`, e eles não
aparecem em `index.json` → `arquivos`. Os números de cada rota estão em `gerencias/{GC}.json` → `rotas[]`.

## Produtos

| id | nome | agrupador no Datasphere |
|---|---|---|
| `cervejas_600` | Vol. Cervejas 600 | Cervejas 600ml Retornavel |
| `cervejas` | Vol. Cervejas TT | Cervejas |
| `sol` | Vol. Sol TT | Sol Premiun |
| `eisenbahn` | Vol. Eisenbahn TT | Eisenbahn |
| `eisenbahn_est` | Vol. Eisenbahn Estilos | Eisenbahn Est |
| `heineken_600` | Vol. Heineken 600 | Heineken - 600ml |
| `eisenbahn_600` | Vol. Eisenbahn 600 | Eisenbahn - 600ml |
| `heineken` | Vol. Heineken TT | Heineken |

`cervejas` é a categoria inteira e já contém as demais: não some os produtos entre si.

## Bloco de indicador

Empresa, gerência, supervisão e rota têm um objeto `produtos`, com uma chave por produto:

```json
{ "meta": 2180.7, "realizado": 1312.6, "atingimento_pct": 60, "diferenca": -868.1, "tendencia": 2039.5,
  "tendencia_pct": 94, "meta_dia": 103.8, "online_hoje": 162.8, "status": "abaixo_do_ritmo",
  "cobertura": { "meta": 97.0, "realizado": 64, "atingimento_pct": 66, "diferenca": -33.0, "online_hoje": 12 } }
```

| Campo | Significado |
|---|---|
| `meta` | META_VOLUME da rota no mês; acima dela, a soma das rotas. Rota sem META_VOLUME e com META_NEG vem com meta 0. |
| `realizado` | Volume faturado até ontem, com nota Acertado, Em Aberto ou Meta Neg, pelo mês, agrupador e rota da meta (critério do SAC). |
| `atingimento_pct` | `realizado / meta`, inteiro. |
| `diferenca` | `realizado - meta`. |
| `tendencia`, `tendencia_pct` | Realizado mais a parte da meta prevista para os dias que faltam, e o % dela sobre a meta. |
| `meta_dia` | Meta de hoje (META_RECUPERAVEL_ROTA). |
| `online_hoje` | Pedidos válidos de hoje, ainda não faturados. |
| `status` | `meta_batida`, `no_ritmo`, `abaixo_do_ritmo` ou `sem_meta`. |
| `cobertura` | Clientes que compraram o produto. `realizado`: até ontem; `online_hoje`: pedido hoje de quem ainda não estava coberto. Soma entre rotas, nunca entre produtos. `null` se o modelo não trouxer cobertura. |

Volume em volume padrão, com uma casa decimal. Sem meta, os campos que dependem dela vêm `null`.

## Estrutura de `gerencias/{GC}.json`

```json
{ "gerencia": { "id": "G1", "nome": "Goiânia 01" },
  "produtos": { "cervejas": { "...": "bloco" } },
  "supervisoes": [ { "id": "SV.G1.1", "nome": "NOME", "rotas": ["111"], "produtos": { "...": "bloco" } } ],
  "rotas": [ { "id": "111", "tipo": "normal", "gerencia": "G1", "supervisao": "SV.G1.1", "vendedor": "NOME",
               "produtos": { "...": "bloco" } } ] }
```

`tipo`: `normal`, `neutraliza`, `virtual` ou `eventual`. Todas entram nos totais.

## Virada e fechamento do mês

Até o fim do 1º dia útil, e enquanto alguma gerência estiver sem META_VOLUME do mês novo, a API mostra o mês anterior:
`mes_referencia.fechamento` = `true`, com `tendencia`, `tendencia_pct`, `meta_dia` e `online_hoje` em `null`. Em
janeiro/2027 ela mostra dezembro nesse período, mas dezembro não é guardado em `fechado/`.

`fechado/{AAAAMM}.json`:

```json
{ "anomes": "202701", "rotulo": "Janeiro/27", "gerado_em": "...", "atualizado_em": "...", "simulado": false,
  "fechamento_final": true, "oficial_em": "2027-02-12T14:30", "fonte_selo": "flash",
  "campos": ["rota", "gerencia", "supervisao", "produtos", "cobertura"], "campos_produto": ["meta", "realizado"],
  "totais": { "empresa": { "cervejas": [82000.0, 81210.4] }, "gerencias": { "G1": { "cervejas": [9000.0, 9120.0] } } },
  "totais_cobertura": { "empresa": { "cervejas": [16953.0, 16100] }, "gerencias": { "G1": { "cervejas": [1599.0, 1610] } } },
  "rotas": [ ["111", "G1", "SV.G1.1", { "cervejas": [100.0, 85.0] }, { "cervejas": [20.0, 19] }] ] }
```

`fechamento_final` = `false` é prévia, e os números ainda podem mudar. `true` é oficial e não muda mais. Leia as colunas
de `rotas` pela posição em `campos`. O campo opcional `exclusoes` (aqui e no `index.json`) lista notas tiradas do
realizado, já descontadas: rota, agrupador, volume e motivo.
