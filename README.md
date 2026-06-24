# ENEM 2025 por Escola — Dashboard Interativo

Pipeline reproduzível para consolidar os Microdados do ENEM 2025 por escola e visualizá-los em um dashboard web interativo com mapa do Brasil, filtros e tabela.

---

## Dashboard público

```
[INSERIR_LINK_AQUI_APOS_DEPLOY]
```

---

## Objetivo

Gerar uma base agregada no nível da escola a partir dos microdados oficiais do INEP,
enriquecida com coordenadas e dados cadastrais do Censo Escolar 2025 e com a divisão
geográfica (região, mesorregião, microrregião) da API do IBGE.

O dashboard permite explorar, filtrar e comparar escolas por:
- Nota média em LC, CH, CN, MT, Redação e Média Geral
- Quantidade de alunos participantes válidos
- Cidade, UF, Região, Mesorregião, Microrregião
- Dependência administrativa e localização urbana/rural
- Top N escolas e filtro de mínimo de alunos

---

## Fontes Oficiais

| Fonte | URL |
|---|---|
| Microdados ENEM 2025 | https://download.inep.gov.br/microdados/microdados_enem_2025.zip |
| Censo Escolar 2025 | https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_2025_.zip |
| IBGE — Localidades | https://servicodados.ibge.gov.br/api/v1/localidades/municipios |
| IBGE — Estimativas pop. 2024 | https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2024/variaveis/9324 |

---

## Dashboard Web

O dashboard principal é o HTML standalone em `web/`. Abra com:

```bash
# Serve os arquivos estáticos (necessário para fetch de dados locais)
python -m http.server 8502 --directory web
# Acesse: http://localhost:8502
```

### Funcionalidades do dashboard

| Funcionalidade | Descrição |
|---|---|
| **Mapa com choropleth** | Municípios coloridos em 10 faixas de verde por população (IBGE 2024) |
| **Destaque geográfico** | Ao filtrar por região/UF/cidade/meso/micro, municípios fora da seleção ficam em escala de cinza; área selecionada mantém cores originais de população |
| **Pontos de escola** | Círculos coloridos por nota selecionada (vermelho escuro→laranja→amarelo→verde escuro) |
| **Hover nas escolas** | Tooltip com nome, scores, ranking, município, população do município |
| **Toggle Mapa / Tabela** | Alterna entre visualização no mapa e tabela completa via botões no header |
| **Filtros em cascata** | Região → UF → Mesorregião → Microrregião → Cidade |
| **Filtros de escola** | Dep. administrativa, localização, mín. alunos, Top N, busca por nome |
| **Ranking duplo** | Tabela exibe "Rank Geral" (todas as escolas) + "Rank Min. Alunos" (ranking recalculado com o filtro de mínimo de alunos ativo) |
| **Legenda dupla** | Faixas de população (choropleth) + escala de notas (pontos de escola) |
| **Download CSV** | Exporta apenas as escolas filtradas (não o arquivo completo) |
| **Click na linha** | Clica na tabela → voa para a escola no mapa |
| **Nomes corretos** | Nomes de municípios com acentuação correta (fonte: API IBGE JSON) |

### Faixas de população (choropleth)

| Faixa | Intervalo | Cor |
|---|---|---|
| 1 | até 15 mil hab. | Verde muito claro |
| 2 | 15.001–25 mil | ↓ |
| 3 | 25.001–35 mil | ↓ |
| 4 | 35.001–50 mil | ↓ |
| 5 | 50.001–75 mil | ↓ |
| 6 | 75.001–100 mil | ↓ |
| 7 | 100.001–150 mil | ↓ |
| 8 | 150.001–250 mil | ↓ |
| 9 | 250.001–500 mil | ↓ |
| 10 | acima de 500 mil | Verde muito escuro |

---

## Estrutura de Pastas

```
enem-2025-escolas-dashboard/
│
├── web/                            ← Dashboard HTML standalone
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── data/
│       ├── enem_escolas_2025.csv       ← exportado pelo pipeline
│       ├── enem_municipios_2025.csv    ← agregado por município
│       ├── municipios_populacao.csv    ← IBGE estimativas 2024
│       └── municipios_brasil.geojson  ← malhas municipais IBGE
│
├── app.py                          ← Dashboard Streamlit (alternativo)
├── main.py                         ← Executa o pipeline completo
├── requirements.txt
├── .gitignore
├── README.md
│
├── .streamlit/
│   └── config.toml
│
├── src/
│   ├── config.py                   ← Caminhos, URLs, parâmetros
│   ├── utils.py                    ← Logging e utilitários
│   ├── download_data.py            ← Download ENEM e Censo
│   ├── extract_data.py             ← Extração ZIPs e detecção de CSV
│   ├── process_ibge.py             ← API IBGE → municípios/regiões
│   ├── process_censo.py            ← Censo Escolar → cadastro de escolas
│   ├── process_enem.py             ← Microdados ENEM → agregação por escola
│   └── build_consolidated_school_base.py  ← Cruzamento + métricas + ranking
│
├── data/
│   ├── raw/
│   │   ├── enem/                   ← ZIP + CSV extraído (não versionar)
│   │   └── censo_escolar/          ← ZIP + CSV extraído (não versionar)
│   ├── processed/                  ← Intermediários IBGE e Censo (não versionar)
│   └── final/
│       ├── enem_2025_escolas_consolidado.csv      ← Base final
│       └── enem_2025_escolas_consolidado.parquet  ← Base final (Parquet)
│
├── notebooks/
│   └── 01_pipeline_enem_2025_por_escola.ipynb
│
├── logs/
│   └── pipeline.log
│
└── assets/
```

---

## Instalação de Dependências

```bash
# Clone o repositório
git clone https://github.com/SEU_USUARIO/enem-2025-escolas-dashboard.git
cd enem-2025-escolas-dashboard

# Crie e ative um ambiente virtual (recomendado)
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

# Instale as dependências
pip install -r requirements.txt
```

---

## Como Baixar e Processar os Dados

### Opção 1 — Pipeline automático completo (recomendado)

```bash
python main.py
```

O script fará automaticamente:
1. Download do ZIP dos Microdados ENEM 2025 (~1–3 GB)
2. Download do ZIP do Censo Escolar 2025
3. Extração e detecção automática dos CSVs
4. Processamento via API IBGE (municípios, regiões)
5. Processamento do Censo Escolar (nome e coordenadas das escolas)
6. Agregação eficiente dos microdados ENEM por escola (Polars LazyFrame)
7. Cruzamento das três bases
8. Geração dos rankings Brasil / UF / Município
9. Exportação final em CSV e Parquet

Logs em: `logs/pipeline.log`

### Opção 2 — Notebook interativo

Abra no VSCode (com extensão Jupyter) ou Jupyter Lab:

```bash
jupyter lab notebooks/01_pipeline_enem_2025_por_escola.ipynb
```

Ou no VSCode: abra o arquivo `.ipynb` e clique em "Run All Cells".

---

## Como Abrir o Dashboard

```bash
streamlit run app.py
```

O dashboard abrirá automaticamente em: **http://localhost:8501**

---

## Dicionário da Base Consolidada

| Coluna | Descrição |
|---|---|
| `ano` | Ano do ENEM (2025) |
| `co_escola` | Código da escola (CO_ESCOLA_EDUCACENSO) |
| `no_escola` | Nome da escola (do Censo Escolar) |
| `co_municipio` | Código IBGE do município |
| `no_municipio` | Nome do município |
| `sg_uf` | Sigla do estado |
| `no_uf` | Nome do estado |
| `regiao` | Região do Brasil (Norte, Nordeste, Sudeste, Sul, Centro-Oeste) |
| `mesorregiao` | Mesorregião IBGE |
| `microrregiao` | Microrregião IBGE |
| `regiao_intermediaria` | Região Geográfica Intermediária IBGE |
| `regiao_imediata` | Região Geográfica Imediata IBGE |
| `dependencia_administrativa` | Federal / Estadual / Municipal / Privada |
| `localizacao` | Urbana / Rural |
| `situacao_funcionamento` | Situação da escola no Censo |
| `latitude` | Latitude da escola (Censo Escolar) |
| `longitude` | Longitude da escola (Censo Escolar) |
| `qtd_alunos_validos` | Nº de participantes válidos vinculados à escola |
| `media_lc` | Média de Linguagens e Códigos |
| `media_ch` | Média de Ciências Humanas |
| `media_cn` | Média de Ciências da Natureza |
| `media_mt` | Média de Matemática |
| `media_redacao` | Média de Redação |
| `media_geral` | Média aritmética das 5 notas |
| `mediana_geral` | Mediana da média individual dos alunos |
| `desvio_padrao_geral` | Desvio padrão da média individual |
| `min_geral` | Menor média individual da escola |
| `max_geral` | Maior média individual da escola |
| `percentil_25_geral` | 1º quartil da distribuição de médias da escola |
| `percentil_75_geral` | 3º quartil da distribuição de médias da escola |
| `ranking_brasil_media_geral` | Ranking entre todas as escolas do Brasil |
| `ranking_uf_media_geral` | Ranking dentro do estado |
| `ranking_municipio_media_geral` | Ranking dentro do município |

---

## Explicação das Métricas

**Participante válido:** candidato com:
- Escola informada (CO_ESCOLA_EDUCACENSO não nulo)
- Não treineiro (IN_TREINEIRO = 0)
- Presente nas 4 provas objetivas (TP_PRESENCA_* = 1)
- Notas não nulas e > 0 em todas as 5 avaliações (LC, CH, CN, MT, Redação)

**Média geral da escola** = média aritmética das médias individuais dos alunos válidos.

**Filtro padrão no dashboard:** `qtd_alunos_validos >= 10` (configurável).

---

## Deploy no Streamlit Community Cloud

1. Suba o código no GitHub (sem os dados brutos — ver `.gitignore`)
2. Acesse https://share.streamlit.io
3. Conecte seu repositório GitHub
4. Configure `app.py` como arquivo principal
5. Clique em **Deploy**

### Como publicar a base consolidada

| Tamanho do arquivo | Opção recomendada |
|---|---|
| < 100 MB | Comitar diretamente `data/final/*.parquet` |
| 100 MB – 2 GB | GitHub Releases ou Git LFS |
| > 2 GB | Hugging Face Datasets, Google Drive, Amazon S3, Cloudflare R2 |

**Hugging Face (gratuito, sem limite de tamanho):**
```bash
pip install huggingface_hub
python -c "
from huggingface_hub import HfApi
api = HfApi()
api.upload_file(
    path_or_fileobj='data/final/enem_2025_escolas_consolidado.parquet',
    path_in_repo='enem_2025_escolas_consolidado.parquet',
    repo_id='SEU_USUARIO/enem-2025-escolas',
    repo_type='dataset',
)
"
```

Depois atualize `app.py` para carregar de:
```python
from huggingface_hub import hf_hub_download
path = hf_hub_download(repo_id="SEU_USUARIO/enem-2025-escolas",
                       filename="enem_2025_escolas_consolidado.parquet",
                       repo_type="dataset")
df = pd.read_parquet(path)
```

---

## Como Reproduzir do Zero

```bash
git clone https://github.com/SEU_USUARIO/enem-2025-escolas-dashboard.git
cd enem-2025-escolas-dashboard
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt
python main.py          # ~60 min (download + processamento)
streamlit run app.py    # abre dashboard em localhost:8501
```

---

## Limitações Metodológicas

> ⚠️ **Aviso importante sobre os rankings**
>
> Os resultados do ENEM por escola refletem **apenas o desempenho dos participantes válidos**
> associados às escolas na base do ENEM 2025. As médias podem ser influenciadas por:
> - Seleção/perfil socioeconômico dos alunos
> - Quantidade de participantes por escola
> - Ausência de alunos no dia da prova
> - Regras de vinculação à escola
> - Disponibilidade de dados cadastrais no Censo Escolar
>
> Portanto, os rankings devem ser usados com **cautela** e preferencialmente como
> ferramenta exploratória, **não** como avaliação definitiva da qualidade da escola.

Outras limitações:
- Escolas sem `CO_ESCOLA_EDUCACENSO` nos microdados ENEM são excluídas
- Coordenadas geográficas dependem do Censo Escolar; se ausentes, escola não aparece no mapa
- Escolas com poucos alunos (< 10 por padrão) têm médias estatisticamente instáveis

---

## Sobre os dados brutos e o GitHub

Os arquivos ZIPs brutos do INEP têm vários GB e **não devem ser commitados no GitHub**
(o limite é 100 MiB por arquivo). O `.gitignore` já exclui `data/raw/` e `data/processed/`.

O que pode ser versionado com segurança:
- Todo o código em `src/`, `app.py`, `main.py`
- O notebook em `notebooks/`
- A base **consolidada** `data/final/*.csv` e `*.parquet` **se** tiver tamanho compatível

---

## Notas técnicas

| Ponto | Detalhe |
|---|---|
| **Encoding municipios** | Nomes sempre obtidos da API IBGE (JSON UTF-8). Nomes do CSV ENEM foram descartados por usarem Latin-1 lido como UTF-8, causando acentos corrompidos. |
| **Choropleth não-interativo** | O layer GeoJSON usa `interactive: false` — mouse events passam direto para os círculos de escola, eliminando o conflito de hover. |
| **Rank Min. Alunos** | Computado dinamicamente no browser toda vez que o filtro de mínimo de alunos é alterado. Ordena todas as escolas com `qtd_alunos_validos >= N` por `media_geral` descrescente. |
| **Destaque geográfico** | Municípios fora do filtro recebem `fillColor: '#d4d4d4'` e `fillOpacity: 0.30`. A classificação de qual município pertence a qual região é derivada dos próprios microdados (munGeoMap construído no load). |

---

## Stack Tecnológico

| Ferramenta | Uso |
|---|---|
| Python 3.11+ | Linguagem principal |
| Polars | Leitura eficiente de CSV grande (LazyFrame) |
| DuckDB | Fallback para processamento SQL em grandes CSVs |
| Pandas | Joins, limpeza e etapas menores |
| PyArrow | Exportação Parquet |
| Streamlit | Dashboard web |
| Plotly | Mapa interativo e gráficos |
| Requests | Downloads e API IBGE |
| OpenPyXL | Exportação Excel no dashboard |
