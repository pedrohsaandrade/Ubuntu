# Dashboard de Acidentes nas Rodovias Federais (PRF 2026)

Projeto Django + Pandas + Plotly, seguindo a estrutura do guia do professor,
aplicado à base **datatran2026** (acidentes nas rodovias federais, jan–set/2026).

## O que o painel tem

O painel tem **5 abas**, e os filtros continuam valendo ao trocar de aba:

| Aba | Endereço | Foco |
|---|---|---|
| Visão Geral | `/` | Panorama: KPIs principais, evolução, causas, UFs, mapa |
| Acidentes | `/acidentes/` | Quando e como ocorrem: mês, dia da semana, hora, tipo, clima, zona |
| Mortes | `/mortes/` | Letalidade por tipo, causas que mais matam, mortes por UF, mapa |
| Feridos | `/feridos/` | Graves × leves, situação das pessoas envolvidas, causas |
| Rodovias | `/rodovias/` | BRs com mais acidentes, tipo de pista, traçado, trechos críticos |

Itens da Visão Geral:

- **Filtros (5):** UF, mês, tipo de acidente, classificação (gravidade) e fase do dia
- **KPIs (4):** total de acidentes, mortos, feridos e mortos a cada 100 acidentes
- **Gráficos (8 tipos diferentes):** linha (evolução mensal), rosca (gravidade),
  barras horizontais (causas e tipos que mais matam), colunas (por UF / por município),
  mapa de calor (dia da semana × hora), colunas (clima) e mapa (acidentes fatais)
- **Tabela:** 10 municípios com mais acidentes

## Estrutura

```
projeto_prf/
├── config/                 # configurações do projeto (settings.py, urls.py)
├── dashboard/
│   ├── views.py            # dados (Pandas), filtros e uma função por aba
│   ├── urls.py             # uma rota para cada aba
│   └── templates/dashboard/
│       ├── base.html       # cabeçalho, menu de abas, filtros e KPIs (comum a todas)
│       ├── _card.html      # "caixinha" padrão de cada gráfico
│       ├── index.html      # aba Visão Geral
│       ├── acidentes.html  # aba Acidentes
│       ├── mortes.html     # aba Mortes
│       ├── feridos.html    # aba Feridos
│       └── rodovias.html   # aba Rodovias
├── data/datatran2026.csv   # base de dados
├── eda_teste.py            # análise exploratória (prompts 1 a 4 do guia)
├── requirements.txt
└── manage.py
```

## Como rodar (Ubuntu/WSL2 no VS Code)

1. Descompacte o zip numa pasta do Ubuntu, por exemplo `~/projeto_prf`:
   ```bash
   cd ~
   unzip /mnt/c/Users/SEU_USUARIO/Downloads/projeto_prf.zip
   cd projeto_prf
   code .
   ```
2. No terminal do VS Code (WSL), crie e ative o ambiente virtual:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
   (Se der erro no `venv`: `sudo apt install python3-venv` e repita.)
3. Instale as bibliotecas:
   ```bash
   pip install -r requirements.txt
   ```
4. Rode a análise exploratória (opcional, mostra os resultados no terminal):
   ```bash
   python eda_teste.py
   ```
5. Inicie o servidor:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
6. Abra no navegador do Windows: <http://localhost:8000>

## Usando Excel em vez de CSV

O trabalho pede um arquivo Excel. O painel já lê `.xlsx` automaticamente:
se existir um `.xlsx` na pasta `data/`, ele é usado no lugar do CSV.
Para gerar o Excel a partir do CSV:

```bash
python -c "import pandas as pd; pd.read_csv('data/datatran2026.csv', sep=';', decimal=',', encoding='latin-1').to_excel('data/datatran2026.xlsx', index=False)"
```

(A conversão leva cerca de 1 minuto. O CSV carrega mais rápido; o resultado é o mesmo.)

## Prompts para usar com a IA no VS Code

Úteis para explicar o código ou evoluir o painel:

- "Explique linha por linha a função `index` do arquivo `dashboard/views.py` para um iniciante."
- "Explique o que faz o `@lru_cache` na função `carregar_dados`."
- "Adicione ao dashboard um filtro por condição meteorológica, seguindo o padrão dos filtros existentes em `views.py` e `index.html`."
- "Adicione um KPI com o percentual de acidentes ocorridos à noite (fase_dia = 'Plena Noite')."
- "Crie um gráfico de barras com os acidentes por BR (coluna `br`), mostrando as 15 rodovias com mais acidentes."

## Problemas comuns

| Erro | Solução |
|---|---|
| `ModuleNotFoundError: No module named 'django'` | O venv não está ativo: `source venv/bin/activate` |
| `That port is already in use` | `python manage.py runserver 8001` e acesse `localhost:8001` |
| Gráficos não aparecem | Precisa de internet (Tailwind, Plotly e o mapa vêm de CDN) |
| `UnicodeDecodeError` ao ler o CSV | Use `encoding="latin-1"` no `read_csv` |
