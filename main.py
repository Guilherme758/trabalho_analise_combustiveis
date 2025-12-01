from typing import List

import datetime
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
import textwrap

def arredondar_duas_casas(num: float) -> float:
    return round(num, 2)

def converter_para_data(valor: str) -> datetime.date:
    # Converte para um objeto data a partir do formato no csv
    data = datetime.datetime.strptime(valor, "%d/%m/%Y").date()
    
    # Cria um objeto data com dia sempre 1 para possibilitar agregações mensais
    data = datetime.date(data.year, data.month, 1)
    
    return data

def agrupar_e_arredondar_valores(dataset: pd.DataFrame, colunas: List[str]) -> pd.DataFrame:
    # Agrupamento por campos chave do dataset e geração de coluna de média (Semelhante a SELECT com GROUP BY do SQL)
    dataset = dataset.groupby(colunas).aggregate({"Valor de Venda": "mean"}).reset_index()
    
    # Arrendonda o valor da média gerada acima para duas casas decimais. Aplica função própria (arredondar_duas_casas) em cada linha do dataset
    dataset["Valor de Venda"] = dataset["Valor de Venda"].astype(float).apply(arredondar_duas_casas)
    
    return dataset
    

st.set_page_config(page_title="Dashboard Combustíveis Poços de Caldas", layout="wide")

st.title("📊 Dashboard Sobre os preços de Combustíveis de Poços de Caldas – Visualização Interativa com Streamlit")
st.write("Este Dashboard tem como função exibir e analisar os preços dos diferentes tipos de combustíveis nos postos de Poços de Caldas ao longo do primeiro semestre de 2025.")

# ----------------------------
# 1) Carregar dados (CSV reais)
# ----------------------------
@st.cache_data
def carregar_dados() -> pd.DataFrame:
    # Importação do dado
    dataset = pd.read_csv("data/PRECOS_COMBUSTIVEIS_POCOS.csv", sep=";")
    
    # Tratamento dos dados conforme o necessário para as análises
    dataset["Data da Coleta"] = dataset["Data da Coleta"].apply(converter_para_data) # Converte a string representando uma data para objeto de data válido usando uma função própria
    dataset["Valor de Venda"] = dataset["Valor de Venda"].str.replace(',', '.').astype(float) # Converte o campo Valor de Venda para float, possibilitando que a média seja feita sem dar erro
    
    # Agrupamento dos dados para uso apenas das colunas chave e do valor
    dataset = agrupar_e_arredondar_valores(dataset, ["Revenda", "Produto", "Data da Coleta", "Bandeira"])
    
    return dataset

dataset = carregar_dados()

st.sidebar.header("Seleção de gráficos e filtros")

# ----------------------------
# Sidebar – seleção de filtros
# ----------------------------

# Escolhe o tipo de gráfico
tipo_visualizacao = st.sidebar.radio(
    "Selecione um tipo de visualização:",
    options=["Resumo Estatísco Simples", "Evolução de preços mensal", "Distribuição de preços por parâmetro", "Quantidade de registros por parâmetro"],
    index=None # None serve para que o radio não com uma escolha prévia
)

if tipo_visualizacao is not None:
    st.subheader(f"📈 {tipo_visualizacao}")

if tipo_visualizacao in ["Evolução de preços mensal", "Resumo Estatísco Simples"]:
    # Ordena as datas
    options_data = sorted(dataset["Data da Coleta"].unique())

    data_inicio, data_fim = st.sidebar.select_slider(
        "Selecione um intervalo",
        options=options_data,
        value=(options_data[0], options_data[-1])
    )

    options_revenda = list(dataset["Revenda"].unique()) # Converte para lista para que possa ser feito o insert abaixo
    options_revenda.insert(0, "Nenhum") # Insere Nenhum na posição 0 da lista (Indica que o usuário não selecionou nada)

    revenda = st.sidebar.selectbox(
        "Selecione uma revenda:", 
        options=options_revenda
    )

    options_tipo_combustivel = list(dataset["Produto"].unique())
    options_tipo_combustivel.insert(0, "Nenhum")

    tipo_combustivel = st.sidebar.selectbox(
        "Selecione um tipo de combustível:", 
        options=options_tipo_combustivel
    )

    options_bandeira = list(dataset["Bandeira"].unique())
    options_bandeira.insert(0, "Nenhum")

    bandeira = st.sidebar.selectbox(
        "Selecione uma Bandeira:", 
        options=options_bandeira
    )

    if tipo_visualizacao == "Evolução de preços mensal":
        tipo_grafico = st.sidebar.radio(
            "Tipo de gráfico:",
            ["Linha", "Barras"]
        )

    # ----------------------------
    # 2) Preparar dados
    # ----------------------------

    # Agrupa fazendo sempre a média dos valores ou filtra os dados de acordo com a escolha do usuário.
    if revenda == "Nenhum":
        dados_finais = agrupar_e_arredondar_valores(dataset, ["Produto", "Data da Coleta", "Bandeira"])
    else:
        dados_finais = dataset[dataset["Revenda"] == revenda]

    if tipo_combustivel == "Nenhum":
        dados_finais = agrupar_e_arredondar_valores(dados_finais, ["Data da Coleta", "Bandeira"])
    else:
        dados_finais = dados_finais[dados_finais["Produto"] == tipo_combustivel]

    if bandeira == "Nenhum":
        dados_finais = agrupar_e_arredondar_valores(dados_finais, ["Data da Coleta"])
    else:
        dados_finais = dados_finais[dados_finais["Bandeira"] == bandeira]

    # Filtro do slider de data    
    dados_finais = dados_finais[(dados_finais["Data da Coleta"] >= data_inicio) & (dados_finais["Data da Coleta"] <= data_fim)]

    # ----------------------------
    # 3) Exibição interativa do gráfico
    # ----------------------------
    plot_fig, plot_ax = plt.subplots(figsize=(8,4))
    
    if tipo_visualizacao == "Resumo Estatísco Simples":
        tipo_grafico = "Barras"
        
        valores = [
            dados_finais["Valor de Venda"].mean(), 
            dados_finais["Valor de Venda"].median(), 
            dados_finais["Valor de Venda"].min(), 
            dados_finais["Valor de Venda"].max(),
        ]
        
        labels = ["Média", "Mediana", "Mínimo", "Máximo"]
        
        width = 0.6
    else:
        valores = dados_finais["Valor de Venda"]
        labels = dados_finais["Data da Coleta"]
        width = 5

    # Traz evolução de acordo com o tempo
    if tipo_grafico == "Linha":
        # Converte a Data da Coleta em string para que o matplotlib coloque apenas as datas que existem no dataset no eixo X
        plot_ax.plot(labels.astype(str), valores, marker="o", linewidth=2)
        plot_ax.set_title(f"Valor de Venda Mensal")

    # Barras
    else: 
        plot_ax.bar(labels, valores, color="royalblue", width=width)
        plot_ax.set_title(f"Valor de Venda Mensal")

    # Força a visualização das duas casas decimais no eixo Y, pois o gráfico de barras tende a arredondar o valor para inteiro
    plot_ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f'))

elif tipo_visualizacao in ["Distribuição de preços por parâmetro", "Quantidade de registros por parâmetro"]:
    options_parametro = ["Revenda", "Produto", "Data da Coleta", "Bandeira"]
    
    parametro = st.sidebar.selectbox(
        "Selecione um parâmetro:", 
        options=options_parametro
    )
    
    labels = dataset[parametro]
    
    if parametro == "Revenda":
        # Limita a linha a 7 caracteres e faz um quebra caso passe disso somente para o campo revenda
        labels = [textwrap.fill(l, 7) for l in dataset[parametro]]    
    
    if tipo_visualizacao == "Distribuição de preços por parâmetro":     
        plot_fig, plot_ax = plt.subplots(figsize=(10,8))
        
        sns.boxplot(data=dataset, x=labels, y=dataset["Valor de Venda"], ax=plot_ax)
        plot_ax.set_title(f"Distribuição de Preços por {parametro}")
    
    else:
        plot_fig, plot_ax = plt.subplots(figsize=(10,8))
        sns.countplot(data=dataset, x=labels)
        
if tipo_visualizacao is not None:
    st.pyplot(plot_fig)


# ----------------------------
# 5) Tabela com dados brutos
# ----------------------------
with st.expander("📄 Ver dados brutos"):
    st.dataframe(dataset)
    
# Conclusão
st.title("Conclusão")
st.write("""
A análise dos preços de combustíveis revelou que, de modo geral, existe um comportamento relativamente estável no conjunto dos dados, já que a média e a mediana permanecem próximas na maior parte das observações.

Por outro lado, quando comparamos os valores mínimo e máximo, percebemos uma variação significativa entre as revendas. Essa diferença sugere que fatores como localização, bandeira, concorrência e custos operacionais influenciam diretamente o preço final ao consumidor. Em alguns casos, encontramos postos que vendem muito abaixo da média — possivelmente por promoções ou estratégias comerciais — enquanto outros apresentam valores bem acima do padrão, indicando margens maiores ou condições de mercado menos competitivas.

Ao analisar a evolução dos preços ao longo do tempo, observamos oscilações mensais, o que pode refletir mudanças de mercado, como alterações no custo de aquisição ou variações de demanda. Já as visualizações de distribuição, como boxplots, mostraram a presença de outliers, reforçando que existem pontos fora do comportamento típico e que eles merecem atenção especial.

De forma geral, os resultados mostram que o mercado tem tendências centrais bem definidas, mas também apresenta variações importantes que ajudam a explicar o comportamento dos preços entre diferentes postos e ao longo do tempo. Essa combinação de análise estatística e visualização permite compreender melhor o cenário e abre espaço para explorar causas mais profundas ou modelos de previsão no futuro."""
)