"""
Dashboard de Acidentes nas Rodovias Federais - PRF (datatran 2026)

Arquitetura (seguindo o guia do professor):
  - Camada de Dados (Pandas)   -> carregar_dados(): lê e limpa a base (papel do Power Query)
  - Camada de Lógica (Views)   -> uma função por aba: aplica filtros e calcula KPIs (papel do DAX)
  - Camada de Apresentação     -> templates HTML + gráficos Plotly (papel da tela do Power BI)

Abas:  Visão Geral (/)  |  Acidentes  |  Mortes  |  Feridos  |  Rodovias
"""
from functools import lru_cache
from pathlib import Path

import pandas as pd
import plotly.express as px
from django.conf import settings
from django.shortcuts import render
from plotly.offline import get_plotlyjs_version, plot

PASTA_DADOS = Path(settings.BASE_DIR) / "data"

MESES = {1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
         7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez"}
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]

# Paleta da identidade visual da PMPB (Manual de Identidade Visual 2026):
# vermelho institucional, preto, cinzas K80/K50/K30 e o verde do brasão
PRINCIPAL = "#575757"   # cinza K80 - cor padrão das séries
VERMELHO = "#E30613"    # vermelho institucional - mortes e destaques
PRETO = "#000000"
CINZA_MEDIO = "#9D9D9D" # cinza K50
CINZA = "#C6C6C6"       # cinza K30
VERDE = "#009640"       # verde do brasão
CORES_CLASSIF = {
    "Sem Vítimas": CINZA,
    "Com Vítimas Feridas": PRINCIPAL,
    "Com Vítimas Fatais": VERMELHO,
}
CORES_FASE = {"Amanhecer": CINZA, "Pleno dia": CINZA_MEDIO,
              "Anoitecer": PRINCIPAL, "Plena Noite": PRETO}
CORES_ZONA = {"Rural": VERDE, "Urbana": PRINCIPAL}
# Escalas sequenciais (claro = pouco, escuro = muito)
ESCALA_CINZA = ["#f7f7f7", "#e6e6e6", "#c6c6c6", "#9d9d9d", "#575757", "#2b2b2b", "#000000"]
ESCALA_VERMELHA = ["#fff5f5", "#fcd2d4", "#f58a90", "#E30613", "#a5040e", "#5c0207"]
# Sequência para categorias (rodovias): cores do brasão e suas variações
CORES_CATEGORIAS = ["#E30613", "#000000", "#009640", "#9D9D9D", "#7a0a0f", "#575757", "#7cc68f", "#f58a90"]

# Ícones (traços SVG no estilo Heroicons) usados nas abas e nos KPIs
ICONES = {
    "geral": "M3.75 6A2.25 2.25 0 0 1 6 3.75h2.25A2.25 2.25 0 0 1 10.5 6v2.25a2.25 2.25 0 0 1-2.25 2.25H6a2.25 2.25 0 0 1-2.25-2.25V6ZM3.75 15.75A2.25 2.25 0 0 1 6 13.5h2.25a2.25 2.25 0 0 1 2.25 2.25V18a2.25 2.25 0 0 1-2.25 2.25H6A2.25 2.25 0 0 1 3.75 18v-2.25ZM13.5 6a2.25 2.25 0 0 1 2.25-2.25H18A2.25 2.25 0 0 1 20.25 6v2.25A2.25 2.25 0 0 1 18 10.5h-2.25a2.25 2.25 0 0 1-2.25-2.25V6ZM13.5 15.75a2.25 2.25 0 0 1 2.25-2.25H18a2.25 2.25 0 0 1 2.25 2.25V18A2.25 2.25 0 0 1 18 20.25h-2.25A2.25 2.25 0 0 1 13.5 18v-2.25Z",
    "alerta": "M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126ZM12 15.75h.007v.008H12v-.008Z",
    "cruz": "M12 3v18M7 8.25h10",
    "saude": "M12 9v6m3-3H9m12 0a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
    "estrada": "M8.25 3 4.5 21M15.75 3l3.75 18M12 4.5v2.25m0 3.75v2.25m0 3.75v2.25",
    "escudo": "M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285Z",
    "calendario": "M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 0 1 2.25-2.25h13.5A2.25 2.25 0 0 1 21 7.5v11.25m-18 0A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75m-18 0v-7.5A2.25 2.25 0 0 1 5.25 9h13.5A2.25 2.25 0 0 1 21 11.25v7.5",
    "nuvem": "M2.25 15a4.5 4.5 0 0 0 4.5 4.5H18a3.75 3.75 0 0 0 1.332-7.257 3 3 0 0 0-3.758-3.848 5.25 5.25 0 0 0-10.233 2.33A4.502 4.502 0 0 0 2.25 15Z",
    "grafico": "M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 0 1 3 19.875v-6.75ZM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V8.625ZM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V4.125Z",
    "mapa": "M9 6.75V15m6-6v8.25m.503 3.498 4.875-2.437c.381-.19.622-.58.622-1.006V4.82c0-.836-.88-1.38-1.628-1.006l-3.869 1.934c-.317.159-.69.159-1.006 0L9.503 3.252a1.125 1.125 0 0 0-1.006 0L3.622 5.689C3.24 5.88 3 6.27 3 6.695V19.18c0 .836.88 1.38 1.628 1.006l3.869-1.934c.317-.159.69-.159 1.006 0l4.994 2.497c.317.158.69.158 1.006 0Z",
}

# Abas do menu: rota, texto, ícone e descrição exibida no topo da página
ABAS = [
    {"rota": "index", "nome": "Visão Geral", "icone": ICONES["geral"],
     "desc": "Panorama dos acidentes nas rodovias federais: volume, gravidade, causas e onde acontecem."},
    {"rota": "acidentes", "nome": "Acidentes", "icone": ICONES["alerta"],
     "desc": "Quando e em que condições os acidentes acontecem: mês, dia da semana, hora, clima e tipo de via."},
    {"rota": "mortes", "nome": "Mortes", "icone": ICONES["cruz"],
     "desc": "Os acidentes mais letais: tipos e causas que mais matam, horários e locais críticos."},
    {"rota": "feridos", "nome": "Feridos", "icone": ICONES["saude"],
     "desc": "Gravidade das lesões e situação das pessoas envolvidas nos acidentes."},
    {"rota": "rodovias", "nome": "Rodovias", "icone": ICONES["estrada"],
     "desc": "Quais BRs e trechos concentram os acidentes, e como o tipo de pista influencia a letalidade."},
]


# ===========================================================================
# 1. CAMADA DE DADOS
# ===========================================================================
@lru_cache(maxsize=1)  # lê o arquivo só uma vez; as próximas requisições usam a memória
def carregar_dados() -> pd.DataFrame:
    """Lê a base (Excel .xlsx ou CSV) e prepara as colunas usadas no painel."""
    xlsx = sorted(PASTA_DADOS.glob("*.xlsx"))
    if xlsx:
        df = pd.read_excel(xlsx[0])  # requer: pip install openpyxl
    else:
        csv = sorted(PASTA_DADOS.glob("*.csv"))[0]
        # A base da PRF usa ';' como separador, ',' como decimal e codificação latin-1
        df = pd.read_csv(csv, sep=";", decimal=",", encoding="latin-1")

    df["data"] = pd.to_datetime(df["data_inversa"], errors="coerce")
    df["mes"] = df["data"].dt.month
    df["mes_nome"] = df["mes"].map(MESES)
    df["hora"] = pd.to_numeric(df["horario"].astype(str).str[:2], errors="coerce")
    df["classificacao_acidente"] = df["classificacao_acidente"].fillna("Não informado")
    # Na base da PRF, uso_solo "Sim" = trecho urbano e "Não" = trecho rural
    df["zona"] = df["uso_solo"].map({"Sim": "Urbana", "Não": "Rural"})
    df["rodovia"] = "BR-" + df["br"].astype(str).str.zfill(3)
    return df


# ===========================================================================
# 2. FUNÇÕES AUXILIARES (evitam repetir código em todas as abas)
# ===========================================================================
def para_html(fig, altura: int = 360) -> str:
    """Aplica o tema visual do painel e converte a figura Plotly em <div> HTML."""
    fig.update_layout(
        template="plotly_white",
        height=fig.layout.height or altura,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",   # fundo transparente: usa a cor do cartão
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, Helvetica, sans-serif", size=12, color="#333333"),
        separators=",.",                 # números no padrão brasileiro (1.234,5)
        hoverlabel=dict(bgcolor="white", bordercolor="#C6C6C6",
                        font=dict(family="Arial, sans-serif", size=12, color="#000000")),
        legend=dict(font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
        coloraxis_colorbar=dict(thickness=10, outlinewidth=0, tickfont=dict(size=10)),
    )
    # Eixos discretos: grade bem clara, sem linha do zero
    fig.update_xaxes(gridcolor="#ededed", zeroline=False, linecolor="#C6C6C6",
                     title_font=dict(size=11, color="#757575"))
    fig.update_yaxes(gridcolor="#ededed", zeroline=False, linecolor="#C6C6C6",
                     title_font=dict(size=11, color="#757575"))
    # Cantos arredondados só em barras simples (em barras empilhadas ficaria estranho)
    barras = [t for t in fig.data if t.type == "bar"]
    if any(t.orientation != "h" for t in barras):
        fig.update_xaxes(showgrid=False)   # barras verticais: só a grade horizontal
    if len(barras) == 1:
        fig.update_layout(barcornerradius=4)
    return plot(fig, output_type="div", include_plotlyjs=False,
                config={"displaylogo": False, "responsive": True,
                        "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]})


def fmt(n) -> str:
    """Número no padrão brasileiro: 54895 -> 54.895"""
    return f"{n:,.0f}".replace(",", ".")


def pct(parte, total) -> str:
    """Percentual no padrão brasileiro: 0,072 -> 7,2%"""
    return f"{(parte / total if total else 0):.1%}".replace(".", ",")


def dec(n, casas=1) -> str:
    """Decimal no padrão brasileiro: 8.4 -> 8,4"""
    return f"{n:.{casas}f}".replace(".", ",")


def barras_h(serie: pd.Series, eixo: str, cor: str = PRINCIPAL, altura: int = 400) -> str:
    """Barras horizontais a partir de uma Series (índice = categoria, valor = número)."""
    dados = serie.sort_values().reset_index()
    dados.columns = ["categoria", "valor"]
    fig = px.bar(dados, x="valor", y="categoria", orientation="h",
                 labels={"valor": eixo, "categoria": ""}, text="valor")
    fig.update_traces(marker_color=cor, texttemplate="%{text:,.4~f}", textposition="outside",
                      textfont=dict(size=11, color="#333333"), cliponaxis=False,
                      hovertemplate="<b>%{y}</b><br>" + eixo + ": %{x:,.4~f}<extra></extra>")
    # folga de 18% à direita para o número no fim da barra não ser cortado
    fig.update_xaxes(showgrid=False, showticklabels=False, title=None,
                     range=[0, float(dados["valor"].max() or 1) * 1.18])
    return para_html(fig, altura)


def rosca(serie: pd.Series, cores: dict | None = None, centro: str = "", altura: int = 360) -> str:
    """Gráfico de rosca a partir de uma Series, com o total escrito no centro."""
    dados = serie.reset_index()
    dados.columns = ["categoria", "valor"]
    fig = px.pie(dados, names="categoria", values="valor", hole=0.62,
                 color="categoria", color_discrete_map=cores or {},
                 color_discrete_sequence=[PRINCIPAL, VERMELHO, VERDE, CINZA, PRETO])
    fig.update_traces(textinfo="percent", textfont_size=11, sort=False,
                      marker=dict(line=dict(color="white", width=2)),
                      hovertemplate="<b>%{label}</b><br>%{value:,.0f} (%{percent})<extra></extra>")
    total = fmt(dados["valor"].sum())
    fig.add_annotation(text=f"<b style='font-size:20px;color:#000000'>{total}</b><br>"
                            f"<span style='font-size:11px;color:#575757'>{centro}</span>",
                       showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper")
    fig.update_layout(legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"))
    return para_html(fig, altura)


def calor_dia_hora(df: pd.DataFrame, valor: str, escala=None, rotulo: str = "Acidentes") -> str:
    """Mapa de calor dia da semana x hora (soma da coluna 'valor')."""
    tabela = (df.pivot_table(index="dia_semana", columns="hora", values=valor,
                             aggfunc="sum", fill_value=0)
                .reindex(index=[d for d in DIAS if d in df["dia_semana"].unique()],
                         columns=range(24), fill_value=0))  # sempre as 24 horas
    fig = px.imshow(tabela, aspect="auto", color_continuous_scale=escala or ESCALA_CINZA,
                    labels={"x": "Hora do dia", "y": "", "color": rotulo})
    fig.update_xaxes(dtick=2, showgrid=False)
    fig.update_yaxes(showgrid=False)
    fig.update_traces(xgap=2, ygap=2,
                      hovertemplate="%{y}, %{x}h<br>" + rotulo + ": %{z:,.0f}<extra></extra>")
    return para_html(fig)


def estilo_mapa(fig, zoom: bool = False, altura: int = 480) -> str:
    """
    Aplica o mesmo fundo de mapa a todos os mapas.
    zoom=False -> mostra o Brasil inteiro; zoom=True -> aproxima nos pontos (ex.: UF filtrada).
    """
    fig.update_geos(scope="south america", showcountries=True, countrycolor="#9D9D9D",
                    showsubunits=True, subunitcolor="#C6C6C6", showframe=False,
                    showland=True, landcolor="#f2f2f2", showocean=True, oceancolor="#ffffff",
                    showlakes=False, bgcolor="rgba(0,0,0,0)")
    if zoom:
        fig.update_geos(fitbounds="locations")
    else:
        fig.update_geos(lataxis_range=[-34, 6], lonaxis_range=[-75, -33])
    return para_html(fig, altura)


def coords_validas(df: pd.DataFrame) -> pd.DataFrame:
    """Mantém só as linhas com latitude/longitude dentro do Brasil (remove erros de digitação)."""
    geo = df.dropna(subset=["latitude", "longitude"])
    return geo[geo["latitude"].between(-34, 6) & geo["longitude"].between(-75, -32)]


def mapa_pontos(df: pd.DataFrame, tamanho: str, cor: str, zoom: bool = False) -> str | None:
    """Mapa com um ponto por acidente (tamanho proporcional à coluna 'tamanho')."""
    geo = coords_validas(df[df[tamanho] > 0])
    if geo.empty:
        return None
    fig = px.scatter_geo(geo, lat="latitude", lon="longitude", size=tamanho, size_max=12,
                         hover_name="municipio",
                         hover_data={"uf": True, "rodovia": True, tamanho: True,
                                     "tipo_acidente": True, "latitude": False, "longitude": False})
    fig.update_traces(marker_color=cor, marker_opacity=0.5, marker_line_width=0)
    return estilo_mapa(fig, zoom)


def mapa_bolhas(df: pd.DataFrame, nivel: str, tamanho: str, cor: str, escala: str,
                rotulos: dict, zoom: bool = False, max_bolhas: int = 400) -> str | None:
    """
    Mapa de bolhas agregado por 'nivel' (uf ou municipio):
    a bolha fica na posição média dos acidentes, o tamanho mostra 'tamanho'
    e a cor mostra 'cor' (ambas colunas calculadas abaixo).
    """
    geo = coords_validas(df)
    if geo.empty:
        return None
    chaves = [nivel, "uf"] if nivel == "municipio" else [nivel]
    agg = (geo.groupby(chaves, as_index=False)
              .agg(latitude=("latitude", "mean"), longitude=("longitude", "mean"),
                   acidentes=("id", "count"), mortos=("mortos", "sum"),
                   feridos=("feridos", "sum"), graves=("feridos_graves", "sum")))
    agg["letalidade"] = (agg["mortos"] / agg["acidentes"] * 100).round(1)
    agg["pct_graves"] = (agg["graves"] / agg["feridos"].where(agg["feridos"] > 0) * 100).round(1).fillna(0)
    agg = agg[agg[tamanho] > 0].nlargest(max_bolhas, tamanho)
    if agg.empty:
        return None
    # Escala de cor até o percentil 95 dos locais com 10+ acidentes: evita que lugares com 1 ou 2 acidentes
    # (ex.: 1 acidente com 1 morte = "100 mortos/100") distorçam as cores
    relevantes = agg.loc[agg["acidentes"] >= 10, cor]
    if relevantes.empty:
        relevantes = agg[cor]
    teto = float(relevantes.quantile(0.95)) or float(relevantes.max()) or 1
    fig = px.scatter_geo(agg, lat="latitude", lon="longitude", size=tamanho, color=cor,
                         size_max=40 if nivel == "uf" else 22,
                         color_continuous_scale=escala, range_color=(0, teto), hover_name=nivel,
                         hover_data={"acidentes": True, "mortos": True, "feridos": True,
                                     "letalidade": ":.1f", "pct_graves": ":.1f",
                                     "latitude": False, "longitude": False},
                         labels=rotulos)
    fig.update_traces(marker_opacity=0.75, marker_line_width=0.5, marker_line_color="white")
    fig.update_layout(coloraxis_colorbar=dict(title=rotulos.get(cor, cor), thickness=12))
    return estilo_mapa(fig, zoom)


ROTULOS_MAPA = {"acidentes": "Acidentes", "mortos": "Mortos", "feridos": "Feridos",
                "letalidade": "Mortos/100 acid.", "pct_graves": "% feridos graves",
                "municipio": "Município", "uf": "UF"}


def preparar(request, aba: str):
    """Lê os filtros da URL, filtra o DataFrame e monta o contexto comum a todas as abas."""
    base = carregar_dados()
    filtros = {campo: request.GET.get(campo, "")
               for campo in ["uf", "mes", "tipo", "classificacao", "fase"]}

    df = base
    if filtros["uf"]:
        df = df[df["uf"] == filtros["uf"]]
    if filtros["mes"].isdigit():
        df = df[df["mes"] == int(filtros["mes"])]
    if filtros["tipo"]:
        df = df[df["tipo_acidente"] == filtros["tipo"]]
    if filtros["classificacao"]:
        df = df[df["classificacao_acidente"] == filtros["classificacao"]]
    if filtros["fase"]:
        df = df[df["fase_dia"] == filtros["fase"]]

    # "Etiquetas" dos filtros ativos, cada uma com o link que remove aquele filtro
    nomes = {"uf": "UF", "mes": "Mês", "tipo": "Tipo", "classificacao": "Classificação", "fase": "Fase do dia"}
    chips = []
    for campo, valor in filtros.items():
        if valor:
            restante = request.GET.copy()
            restante.pop(campo)
            exibir = MESES.get(int(valor), valor) if campo == "mes" and valor.isdigit() else valor
            chips.append({"nome": nomes[campo], "valor": exibir, "remover": "?" + restante.urlencode()})

    contexto = {
        "aba": aba,
        "abas": ABAS,
        "pagina": next(a for a in ABAS if a["rota"] == aba),
        "chips": chips,
        "n_filtrado": fmt(len(df)),
        "n_total": fmt(len(base)),
        "filtros": filtros,
        "query": request.GET.urlencode(),  # mantém os filtros ao trocar de aba
        "vazio": df.empty,
        "plotly_js": get_plotlyjs_version(),
        # o brasão só aparece se o arquivo existir em dashboard/static/dashboard/brasao.png
        "brasao": (Path(__file__).parent / "static" / "dashboard" / "brasao.png").exists(),
        "opcoes": {
            "ufs": sorted(base["uf"].dropna().unique()),
            "meses": [(m, MESES[m]) for m in sorted(base["mes"].dropna().unique().astype(int))],
            "tipos": sorted(base["tipo_acidente"].dropna().unique()),
            "classificacoes": list(CORES_CLASSIF.keys()),
            "fases": sorted(base["fase_dia"].dropna().unique()),
        },
    }
    return df, contexto


def renderizar(request, pagina: str, ctx: dict):
    """Escolhe um ícone e uma cor para cada KPI pelo título e desenha a página."""
    regras = [("mort", "cruz"), ("letal", "cruz"), ("ferid", "saude"), ("iles", "escudo"),
              ("chuva", "nuvem"), ("dia", "calendario"), ("semana", "calendario"),
              ("rodovia", "estrada"), ("pista", "estrada")]
    for k in ctx.get("kpis", []):
        titulo = k["titulo"].lower()
        k["icone"] = next((ICONES[i] for chave, i in regras if chave in titulo), ICONES["alerta"])
        k.setdefault("cor", "blue")
    return render(request, f"dashboard/{pagina}.html", ctx)


# ===========================================================================
# 3. ABAS (uma view para cada página)
# ===========================================================================
def index(request):
    """Aba VISÃO GERAL: panorama de tudo."""
    df, ctx = preparar(request, "index")
    if df.empty:
        return renderizar(request, "index", ctx)

    total, mortos = len(df), int(df["mortos"].sum())
    fatais = int((df["classificacao_acidente"] == "Com Vítimas Fatais").sum())
    ctx["kpis"] = [
        {"titulo": "Acidentes", "valor": fmt(total), "sub": f"{fmt(df['veiculos'].sum())} veículos envolvidos"},
        {"titulo": "Mortos", "valor": fmt(mortos), "sub": f"{pct(fatais, total)} dos acidentes foram fatais", "cor": "red"},
        {"titulo": "Feridos", "valor": fmt(df["feridos"].sum()), "sub": f"{fmt(df['feridos_graves'].sum())} feridos graves", "cor": "gray"},
        {"titulo": "Mortos a cada 100 acidentes", "valor": dec(mortos / total * 100), "sub": "índice de gravidade"},
    ]

    # Linha - evolução mensal
    mensal = df.groupby(["mes", "mes_nome"], as_index=False).agg(acidentes=("id", "count")).sort_values("mes")
    fig = px.line(mensal, x="mes_nome", y="acidentes", markers=True,
                  labels={"mes_nome": "Mês", "acidentes": "Acidentes"})
    fig.update_traces(line_color=PRINCIPAL, line_width=2.5, fill="tozeroy", fillcolor="rgba(87,87,87,0.08)",
                      marker=dict(size=8, color=PRINCIPAL, line=dict(color="white", width=2)),
                      hovertemplate="%{x}: <b>%{y:,.0f}</b> acidentes<extra></extra>")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    ctx["graf_mensal"] = para_html(fig)

    # Rosca - gravidade
    classif = df.loc[df["classificacao_acidente"].isin(CORES_CLASSIF), "classificacao_acidente"].value_counts()
    ctx["graf_classif"] = rosca(classif, CORES_CLASSIF, "acidentes")

    # Barras - causas e tipos que mais matam
    ctx["graf_causas"] = barras_h(df["causa_acidente"].value_counts().head(10), "Acidentes")
    ctx["graf_tipos"] = barras_h(df.groupby("tipo_acidente")["mortos"].sum().nlargest(10), "Mortos", VERMELHO)

    # Colunas - por UF (ou por município, se uma UF foi filtrada)
    nivel = "municipio" if ctx["filtros"]["uf"] else "uf"
    agrup = (df.groupby(nivel, as_index=False)
               .agg(acidentes=("id", "count"), mortos=("mortos", "sum"))
               .nlargest(27, "acidentes"))
    fig = px.bar(agrup, x=nivel, y="acidentes", hover_data=["mortos"],
                 labels={nivel: "Município" if nivel == "municipio" else "UF",
                         "acidentes": "Acidentes", "mortos": "Mortos"})
    fig.update_traces(marker_color=PRINCIPAL)
    ctx["titulo_barras"] = (f"Acidentes por município ({ctx['filtros']['uf']})"
                            if ctx["filtros"]["uf"] else "Acidentes por UF")
    ctx["graf_uf"] = para_html(fig, 340)

    # Mapa de calor, clima, mapa e tabela
    ctx["graf_calor"] = calor_dia_hora(df.assign(um=1), "um")
    clima = df["condicao_metereologica"].value_counts().reset_index()
    fig = px.bar(clima, x="condicao_metereologica", y="count",
                 labels={"condicao_metereologica": "", "count": "Acidentes"})
    fig.update_traces(marker_color=PRINCIPAL)
    ctx["graf_clima"] = para_html(fig)
    # Mapa: bolhas por UF (ou município, se uma UF foi filtrada)
    ctx["graf_mapa"] = mapa_bolhas(df, nivel, "acidentes", "letalidade", ESCALA_VERMELHA[1:], ROTULOS_MAPA, zoom=bool(ctx["filtros"]["uf"]))
    ctx["titulo_mapa"] = ("Acidentes por município" if nivel == "municipio" else "Acidentes por UF") \
        + " (tamanho = acidentes, cor = mortos a cada 100 acidentes)"
    ctx["top_municipios"] = (
        df.groupby(["municipio", "uf"], as_index=False)
          .agg(acidentes=("id", "count"), mortos=("mortos", "sum"), feridos=("feridos", "sum"))
          .nlargest(10, "acidentes").to_dict("records"))
    return renderizar(request, "index", ctx)


def acidentes(request):
    """Aba ACIDENTES: quando, como e em que condições os acidentes acontecem."""
    df, ctx = preparar(request, "acidentes")
    if df.empty:
        return renderizar(request, "acidentes", ctx)

    total = len(df)
    dias = df["data"].nunique()
    noite = (df["fase_dia"] == "Plena Noite").sum()
    fds = df["dia_semana"].isin(["sábado", "domingo"]).sum()
    chuva = df["condicao_metereologica"].isin(["Chuva", "Garoa/Chuvisco"]).sum()
    ctx["kpis"] = [
        {"titulo": "Acidentes", "valor": fmt(total), "sub": f"{fmt(df['veiculos'].sum())} veículos envolvidos"},
        {"titulo": "Média por dia", "valor": dec(total / dias if dias else 0), "sub": f"em {dias} dias com registro"},
        {"titulo": "No fim de semana", "valor": pct(fds, total), "sub": "sábados e domingos (2 de 7 dias)"},
        {"titulo": "Com chuva", "valor": pct(chuva, total), "sub": f"{pct(noite, total)} ocorreram à noite"},
    ]

    # Colunas empilhadas - acidentes por mês e gravidade
    mensal = (df[df["classificacao_acidente"].isin(CORES_CLASSIF)]
                .groupby(["mes", "mes_nome", "classificacao_acidente"], as_index=False)
                .agg(acidentes=("id", "count")).sort_values("mes"))
    fig = px.bar(mensal, x="mes_nome", y="acidentes", color="classificacao_acidente",
                 color_discrete_map=CORES_CLASSIF,
                 category_orders={"classificacao_acidente": list(CORES_CLASSIF)},
                 labels={"mes_nome": "Mês", "acidentes": "Acidentes", "classificacao_acidente": ""})
    fig.update_layout(legend=dict(orientation="h", y=1.08))
    ctx["graf_mensal"] = para_html(fig)

    # Colunas - por dia da semana
    semana = df["dia_semana"].value_counts().reindex(DIAS).fillna(0).reset_index()
    semana.columns = ["dia", "acidentes"]
    fig = px.bar(semana, x="dia", y="acidentes", labels={"dia": "", "acidentes": "Acidentes"})
    fig.update_traces(marker_color=PRINCIPAL)
    ctx["graf_semana"] = para_html(fig)

    # Linha - por hora do dia
    hora = df.groupby("hora").size().reset_index(name="acidentes")
    fig = px.area(hora, x="hora", y="acidentes", labels={"hora": "Hora do dia", "acidentes": "Acidentes"})
    fig.update_traces(line_color=PRINCIPAL, line_width=2.5, fillcolor="rgba(87,87,87,0.12)",
                      hovertemplate="%{x}h: <b>%{y:,.0f}</b> acidentes<extra></extra>")
    fig.update_xaxes(dtick=2, showgrid=False)
    ctx["graf_hora"] = para_html(fig)

    ctx["graf_tipos"] = barras_h(df["tipo_acidente"].value_counts(), "Acidentes", altura=460)
    ctx["graf_fase"] = rosca(df["fase_dia"].value_counts().reindex(list(CORES_FASE)).dropna(), CORES_FASE, "acidentes")
    ctx["graf_zona"] = rosca(df["zona"].value_counts(), CORES_ZONA, "acidentes")
    ctx["graf_clima"] = barras_h(df["condicao_metereologica"].value_counts(), "Acidentes", altura=360)

    # Mapa: concentração de acidentes por município
    ctx["graf_mapa"] = mapa_bolhas(df, "municipio", "acidentes", "acidentes", ESCALA_CINZA[2:], ROTULOS_MAPA, zoom=bool(ctx["filtros"]["uf"]))
    return renderizar(request, "acidentes", ctx)


def mortes(request):
    """Aba MORTES: onde, como e por que as pessoas morrem."""
    df, ctx = preparar(request, "mortes")
    if df.empty:
        return renderizar(request, "mortes", ctx)

    total, mortos = len(df), int(df["mortos"].sum())
    fatais = df[df["mortos"] > 0]
    morte_noite = df.loc[df["fase_dia"] == "Plena Noite", "mortos"].sum()
    ctx["kpis"] = [
        {"titulo": "Mortos", "valor": fmt(mortos), "sub": f"em {fmt(len(fatais))} acidentes fatais", "cor": "red"},
        {"titulo": "Mortos a cada 100 acidentes", "valor": dec(mortos / total * 100), "sub": "índice de gravidade", "cor": "red"},
        {"titulo": "Mortes à noite", "valor": pct(morte_noite, mortos), "sub": "fase do dia = Plena Noite", "cor": "red"},
        {"titulo": "Mortos por acidente fatal", "valor": dec(mortos / len(fatais) if len(fatais) else 0, 2),
         "sub": "média de vítimas fatais", "cor": "red"},
    ]

    # Linha - mortes por mês
    mensal = df.groupby(["mes", "mes_nome"], as_index=False)["mortos"].sum().sort_values("mes")
    fig = px.line(mensal, x="mes_nome", y="mortos", markers=True, labels={"mes_nome": "Mês", "mortos": "Mortos"})
    fig.update_traces(line_color=VERMELHO, line_width=2.5, fill="tozeroy", fillcolor="rgba(227,6,19,0.08)",
                      marker=dict(size=8, color=VERMELHO, line=dict(color="white", width=2)),
                      hovertemplate="%{x}: <b>%{y:,.0f}</b> mortos<extra></extra>")
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    ctx["graf_mensal"] = para_html(fig)

    # Letalidade por tipo: mortos a cada 100 acidentes (só tipos com 30+ acidentes)
    tipo = df.groupby("tipo_acidente").agg(acid=("id", "count"), mortos=("mortos", "sum"))
    tipo = tipo[tipo["acid"] >= 30]
    letal = (tipo["mortos"] / tipo["acid"] * 100).round(1).nlargest(10)
    ctx["graf_letalidade"] = barras_h(letal, "Mortos a cada 100 acidentes", VERMELHO)

    ctx["graf_tipos"] = barras_h(df.groupby("tipo_acidente")["mortos"].sum().nlargest(10), "Mortos", VERMELHO)
    ctx["graf_causas"] = barras_h(df.groupby("causa_acidente")["mortos"].sum().nlargest(10), "Mortos", VERMELHO)

    nivel = "municipio" if ctx["filtros"]["uf"] else "uf"
    ctx["titulo_local"] = "Mortos por município (top 15)" if nivel == "municipio" else "Mortos por UF"
    por_local = df.groupby(nivel)["mortos"].sum().nlargest(15 if nivel == "municipio" else 27)
    fig = px.bar(por_local.reset_index(), x=nivel, y="mortos",
                 labels={nivel: "", "mortos": "Mortos"})
    fig.update_traces(marker_color=VERMELHO)
    ctx["graf_local"] = para_html(fig, 340)

    ctx["graf_calor"] = calor_dia_hora(df, "mortos", ESCALA_VERMELHA, "Mortos")
    ctx["graf_mapa"] = mapa_pontos(df, "mortos", VERMELHO, zoom=bool(ctx["filtros"]["uf"]))
    return renderizar(request, "mortes", ctx)


def feridos(request):
    """Aba FERIDOS: gravidade das lesões e quem sai ileso."""
    df, ctx = preparar(request, "feridos")
    if df.empty:
        return renderizar(request, "feridos", ctx)

    total = len(df)
    graves, leves = int(df["feridos_graves"].sum()), int(df["feridos_leves"].sum())
    pessoas = int(df["pessoas"].sum())
    ctx["kpis"] = [
        {"titulo": "Feridos", "valor": fmt(graves + leves), "sub": f"{dec((graves + leves) / total)} por acidente", "cor": "gray"},
        {"titulo": "Feridos graves", "valor": fmt(graves), "sub": f"{pct(graves, graves + leves)} dos feridos", "cor": "red"},
        {"titulo": "Feridos leves", "valor": fmt(leves), "sub": f"{pct(leves, graves + leves)} dos feridos", "cor": "gray"},
        {"titulo": "Ilesos", "valor": fmt(df["ilesos"].sum()), "sub": f"{pct(df['ilesos'].sum(), pessoas)} das {fmt(pessoas)} pessoas envolvidas", "cor": "green"},
    ]

    # Colunas empilhadas - graves x leves por mês
    mensal = (df.groupby(["mes", "mes_nome"], as_index=False)[["feridos_graves", "feridos_leves"]].sum()
                .sort_values("mes")
                .rename(columns={"feridos_graves": "Graves", "feridos_leves": "Leves"}))
    fig = px.bar(mensal, x="mes_nome", y=["Graves", "Leves"],
                 color_discrete_map={"Graves": VERMELHO, "Leves": CINZA_MEDIO},
                 labels={"mes_nome": "Mês", "value": "Feridos", "variable": ""})
    fig.update_layout(legend=dict(orientation="h", y=1.08))
    ctx["graf_mensal"] = para_html(fig)

    # Rosca - situação de todas as pessoas envolvidas
    situacao = pd.Series({
        "Mortos": df["mortos"].sum(), "Feridos graves": graves, "Feridos leves": leves,
        "Ilesos": df["ilesos"].sum(), "Ignorado": df["ignorados"].sum(),
    })
    ctx["graf_situacao"] = rosca(situacao, {"Mortos": PRETO, "Feridos graves": VERMELHO,
                                            "Feridos leves": CINZA_MEDIO, "Ilesos": VERDE, "Ignorado": "#E6E6E6"},
                                 "pessoas")

    ctx["graf_tipos"] = barras_h(df.groupby("tipo_acidente")["feridos_graves"].sum().nlargest(10), "Feridos graves", VERMELHO)
    ctx["graf_causas"] = barras_h(df.groupby("causa_acidente")["feridos"].sum().nlargest(10), "Feridos", CINZA_MEDIO)

    nivel = "municipio" if ctx["filtros"]["uf"] else "uf"
    ctx["titulo_local"] = "Feridos por município (top 15)" if nivel == "municipio" else "Feridos por UF"
    por_local = (df.groupby(nivel)[["feridos_graves", "feridos_leves"]].sum()
                   .assign(total=lambda t: t.sum(axis=1))
                   .nlargest(15 if nivel == "municipio" else 27, "total")
                   .rename(columns={"feridos_graves": "Graves", "feridos_leves": "Leves"})
                   .reset_index())
    fig = px.bar(por_local, x=nivel, y=["Graves", "Leves"],
                 color_discrete_map={"Graves": VERMELHO, "Leves": CINZA_MEDIO},
                 labels={nivel: "", "value": "Feridos", "variable": ""})
    fig.update_layout(legend=dict(orientation="h", y=1.08))
    ctx["graf_local"] = para_html(fig, 340)

    ctx["graf_calor"] = calor_dia_hora(df, "feridos", ESCALA_CINZA, "Feridos")

    # Mapa: feridos por município (tamanho = feridos, cor = % de feridos graves)
    ctx["graf_mapa"] = mapa_bolhas(df, "municipio", "feridos", "pct_graves", ["#d9d9d9", "#f58a90", "#E30613", "#7a0a0f"], ROTULOS_MAPA, zoom=bool(ctx["filtros"]["uf"]))
    return renderizar(request, "feridos", ctx)


def rodovias(request):
    """Aba RODOVIAS: quais BRs e trechos concentram os acidentes."""
    df, ctx = preparar(request, "rodovias")
    if df.empty:
        return renderizar(request, "rodovias", ctx)

    por_br = (df.groupby("rodovia")
                .agg(acidentes=("id", "count"), mortos=("mortos", "sum"), feridos=("feridos", "sum"))
                .sort_values("acidentes", ascending=False))
    top_br = por_br.index[0]
    letal = por_br[por_br["acidentes"] >= 50]
    letal = (letal["mortos"] / letal["acidentes"] * 100)
    ctx["kpis"] = [
        {"titulo": "Rodovias com acidentes", "valor": fmt(len(por_br)), "sub": "BRs distintas"},
        {"titulo": "Rodovia com mais acidentes", "valor": top_br,
         "sub": f"{fmt(por_br.iloc[0]['acidentes'])} acidentes ({pct(por_br.iloc[0]['acidentes'], len(df))})"},
        {"titulo": "Rodovia mais letal", "valor": letal.idxmax() if not letal.empty else "-",
         "sub": (f"{dec(letal.max())} mortos a cada 100 acidentes (mín. 50)" if not letal.empty else "poucos dados"), "cor": "red"},
        {"titulo": "Em pista simples", "valor": pct((df["tipo_pista"] == "Simples").sum(), len(df)),
         "sub": f"mas {pct(df.loc[df['tipo_pista'] == 'Simples', 'mortos'].sum(), df['mortos'].sum())} das mortes", "cor": "red"},
    ]

    # Barras agrupadas - 15 BRs com mais acidentes (acidentes x mortos)
    top15 = por_br.head(15).reset_index()
    fig = px.bar(top15, x="rodovia", y="acidentes", hover_data=["mortos", "feridos"],
                 labels={"rodovia": "", "acidentes": "Acidentes", "mortos": "Mortos", "feridos": "Feridos"})
    fig.update_traces(marker_color=PRINCIPAL)
    ctx["graf_br"] = para_html(fig, 340)

    # Dispersão - acidentes x mortos por BR (bolha = feridos)
    disp = por_br[por_br["acidentes"] >= 20].reset_index()
    fig = px.scatter(disp, x="acidentes", y="mortos", size="feridos", hover_name="rodovia",
                     labels={"acidentes": "Acidentes", "mortos": "Mortos", "feridos": "Feridos"})
    fig.update_traces(marker_color=PRINCIPAL, marker_opacity=0.6)
    ctx["graf_disp"] = para_html(fig)

    # Tipo de pista: acidentes e mortos lado a lado
    pista = (df.groupby("tipo_pista").agg(Acidentes=("id", "count"), Mortos=("mortos", "sum")))
    pista = (pista / pista.sum() * 100).round(1).reset_index().melt(id_vars="tipo_pista")
    fig = px.bar(pista, x="tipo_pista", y="value", color="variable", barmode="group",
                 color_discrete_map={"Acidentes": PRINCIPAL, "Mortos": VERMELHO},
                 labels={"tipo_pista": "", "value": "% do total", "variable": ""})
    fig.update_layout(legend=dict(orientation="h", y=1.08))
    ctx["graf_pista"] = para_html(fig)

    # Traçado da via (um acidente pode ter mais de um traçado, ex.: "Aclive;Curva")
    tracado = df["tracado_via"].dropna().str.split(";").explode().value_counts().head(10)
    ctx["graf_tracado"] = barras_h(tracado, "Acidentes", altura=360)

    ctx["graf_zona"] = rosca(df["zona"].value_counts(), CORES_ZONA, "acidentes")

    # Tabela - trechos críticos (BR + UF + faixa de 10 km)
    df_t = df.dropna(subset=["km"]).assign(faixa=lambda t: (t["km"] // 10 * 10).astype(int))
    trechos = (df_t.groupby(["rodovia", "uf", "faixa"], as_index=False)
                 .agg(acidentes=("id", "count"), mortos=("mortos", "sum"), feridos=("feridos", "sum"))
                 .nlargest(10, "acidentes"))
    trechos["trecho"] = "km " + trechos["faixa"].astype(str) + " a " + (trechos["faixa"] + 10).astype(str)
    ctx["trechos"] = trechos.to_dict("records")

    # Mapa: cada ponto é um acidente, colorido pela rodovia (8 BRs com mais acidentes)
    top8 = por_br.head(8).index.tolist()
    geo = coords_validas(df[df["rodovia"].isin(top8)])
    if len(geo) > 12000:  # limita a quantidade de pontos para a página não ficar pesada
        geo = geo.sample(12000, random_state=1)
    if not geo.empty:
        fig = px.scatter_geo(geo, lat="latitude", lon="longitude", color="rodovia",
                             category_orders={"rodovia": top8},
                             color_discrete_sequence=CORES_CATEGORIAS,
                             hover_name="municipio",
                             hover_data={"uf": True, "km": True, "tipo_acidente": True,
                                         "latitude": False, "longitude": False},
                             labels={"rodovia": "Rodovia"})
        fig.update_traces(marker_size=4, marker_opacity=0.6, marker_line_width=0)
        fig.update_layout(legend=dict(itemsizing="constant"))
        ctx["graf_mapa"] = estilo_mapa(fig, bool(ctx["filtros"]["uf"]), altura=620)
    return renderizar(request, "rodovias", ctx)
