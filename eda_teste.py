"""
Análise Exploratória (EDA) - Acidentes PRF 2026
Equivale aos Prompts 1 a 4 do guia do professor, adaptados à base datatran.
Rodar com:  python eda_teste.py
"""
import pandas as pd

pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 30)

# ---------------------------------------------------------------- Prompt 1
# Carregamento e inspeção inicial
df = pd.read_csv("data/datatran2026.csv", sep=";", decimal=",", encoding="latin-1")
print("=== 1. INSPEÇÃO INICIAL ===")
print(f"Linhas: {df.shape[0]}  |  Colunas: {df.shape[1]}")
print("\nTipos de dados:\n", df.dtypes)
print("\nValores nulos por coluna:\n", df.isna().sum()[df.isna().sum() > 0])
print("\n5 primeiras linhas:\n", df.head())

# ---------------------------------------------------------------- Prompt 2
# Tipos de acidente: quantidade, mortos e feridos, do maior para o menor
print("\n=== 2. TIPOS DE ACIDENTE ===")
tipos = (df.groupby("tipo_acidente")
           .agg(acidentes=("id", "count"), mortos=("mortos", "sum"), feridos=("feridos", "sum"))
           .sort_values("acidentes", ascending=False))
print(tipos)
print("\nTop 3 tipos com mais acidentes:", ", ".join(tipos.head(3).index))

# ---------------------------------------------------------------- Prompt 3
# Evolução mensal. groupby agrupa as linhas por mês; pivot_table cruza mês x classificação
print("\n=== 3. EVOLUÇÃO MENSAL ===")
df["data"] = pd.to_datetime(df["data_inversa"])
df["mes"] = df["data"].dt.month
mensal = df.groupby("mes").agg(acidentes=("id", "count"), mortos=("mortos", "sum"),
                               feridos=("feridos", "sum"))
print(mensal)
print("\nAcidentes por mês e classificação (pivot_table):")
print(pd.pivot_table(df, index="mes", columns="classificacao_acidente",
                     values="id", aggfunc="count", fill_value=0))

# ---------------------------------------------------------------- Prompt 4
# Perfil por UF: vítimas e participação percentual de mortos e feridos
print("\n=== 4. PERFIL DAS VÍTIMAS POR UF ===")
uf = df.groupby("uf")[["mortos", "feridos_graves", "feridos_leves", "ilesos"]].sum()
uf["pct_mortos_Brasil"] = (uf["mortos"] / uf["mortos"].sum() * 100).round(1)
uf["mortos_por_100_acid"] = (uf["mortos"] / df.groupby("uf").size() * 100).round(1)
print(uf.sort_values("mortos", ascending=False))
