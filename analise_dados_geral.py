import streamlit as st
import pandas as pd
import plotly.express as px
import base64

st.set_page_config(layout="wide", page_title="Análise de Dados | Mão na Massa", page_icon="📊")

# --- Funções Utilitárias ---
@st.cache_data
def to_csv_download_link(df, filename="dados.csv"):
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    return f'<a href="data:file/csv;base64,{b64}" download="{filename}">Clique aqui para baixar o arquivo CSV</a>'

@st.cache_data
def carregar_dados(_arquivo_carregado):
    try:
        if _arquivo_carregado.name.endswith('.csv'):
            df = pd.read_csv(_arquivo_carregado)
        else:
            df = pd.read_excel(_arquivo_carregado)
        
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_datetime(df[col], errors='ignore')
                except (ValueError, TypeError):
                    pass
        return df
    except Exception as e:
        st.error(f"Ocorreu um erro ao ler o arquivo: {e}")
        return None

# --- Início da Aplicação ---
st.title("Ferramenta de Análise de Dados Genérica")

st.header("1. Faça o upload do seu conjunto de dados")
arquivo_carregado = st.file_uploader("Selecione um arquivo CSV ou Excel", type=["csv", "xlsx"], key="uploader")

if arquivo_carregado is not None:
    # Gerenciamento de Sessão para carregar e recarregar dados
    if 'df' not in st.session_state or st.session_state.get('nome_arquivo') != arquivo_carregado.name:
        st.session_state.nome_arquivo = arquivo_carregado.name
        st.session_state.df = carregar_dados(arquivo_carregado)
        # Limpa os outros estados de sessão se um novo arquivo for carregado
        for key in list(st.session_state.keys()):
            if key != 'df' and key != 'nome_arquivo':
                del st.session_state[key]
        st.rerun()
else:
    if st.button("Limpar sessão e começar de novo"):
        st.session_state.clear()
        st.rerun()

if 'df' in st.session_state and st.session_state.df is not None:
    df = st.session_state.df

    # --- Barra Lateral com Filtros ---
    st.sidebar.header("Filtros Dinâmicos")
    df_filtrado = df.copy()
    for coluna in df_filtrado.columns:
        if pd.api.types.is_datetime64_any_dtype(df_filtrado[coluna]):
            min_date = df_filtrado[coluna].min()
            max_date = df_filtrado[coluna].max()
            if min_date != max_date:
                date_range = st.sidebar.date_input(f"Filtrar por {coluna}", [min_date, max_date], key=f"date_filter_{coluna}")
                if len(date_range) == 2:
                    df_filtrado = df_filtrado[df_filtrado[coluna].between(date_range[0], date_range[1])]
        elif df_filtrado[coluna].dtype == 'object':
            valores_unicos = df_filtrado[coluna].unique()
            if len(valores_unicos) < 20:
                selecionados = st.sidebar.multiselect(f"Filtrar por {coluna}", valores_unicos, default=valores_unicos, key=f"multi_filter_{coluna}")
                df_filtrado = df_filtrado[df_filtrado[coluna].isin(selecionados)]
        elif pd.api.types.is_numeric_dtype(df_filtrado[coluna]):
            min_val = float(df_filtrado[coluna].min())
            max_val = float(df_filtrado[coluna].max())
            if min_val != max_val:
                valor_range = st.sidebar.slider(f"Filtrar por {coluna}", min_val, max_val, (min_val, max_val), key=f"slider_filter_{coluna}")
                df_filtrado = df_filtrado[df_filtrado[coluna].between(valor_range[0], valor_range[1])]

    # --- Abas Principais ---
    tab_limpeza, tab_perfil, tab_viz, tab_grupo, tab_ia, tab_dados = st.tabs(["🔧 Limpeza", "📄 Perfil", "📊 Visualização", "📈 Análise de Grupo", "🤖 Insights IA", "📋 Dados Completos"])

    with tab_limpeza:
        st.header("Limpeza e Transformação de Dados")
        st.info("As alterações feitas aqui são salvas na sessão atual e refletidas em todo o aplicativo.")
        with st.expander("Tratar Dados Faltantes"):
            colunas_com_na = df.columns[df.isnull().any()].tolist()
            if not colunas_com_na:
                st.success("Nenhuma coluna com dados faltantes encontrada!")
            else:
                coluna_selecionada_na = st.selectbox("Selecione a coluna para tratar", colunas_com_na)
                estrategia = st.selectbox("Escolha a estratégia", ['Remover Linhas', 'Preencher com a Média', 'Preencher com a Mediana', 'Preencher com a Moda', 'Preencher com um Valor Específico'])
                valor_especifico = None
                if estrategia == 'Preencher com um Valor Específico':
                    valor_especifico = st.text_input("Digite o valor para preencher")
                if st.button("Aplicar Tratamento de Nulos"):
                    if estrategia == 'Remover Linhas':
                        st.session_state.df.dropna(subset=[coluna_selecionada_na], inplace=True)
                    else:
                        fill_value = valor_especifico
                        if estrategia == 'Preencher com a Média':
                            fill_value = st.session_state.df[coluna_selecionada_na].mean()
                        elif estrategia == 'Preencher com a Mediana':
                            fill_value = st.session_state.df[coluna_selecionada_na].median()
                        elif estrategia == 'Preencher com a Moda':
                            fill_value = st.session_state.df[coluna_selecionada_na].mode()[0]
                        st.session_state.df[coluna_selecionada_na].fillna(fill_value, inplace=True)
                    st.success(f"Dados faltantes na coluna '{coluna_selecionada_na}' foram tratados!")
                    st.rerun()

    with tab_perfil:
        st.header("Perfil dos Dados")
        st.write(f"**Número de Linhas:** {df_filtrado.shape[0]}")
        st.write(f"**Número de Colunas:** {df_filtrado.shape[1]}")
        info_df = pd.DataFrame({'Tipo de Dado': df_filtrado.dtypes, 'Valores Faltantes': df_filtrado.isnull().sum()})
        st.dataframe(info_df)
        st.subheader("Estatísticas Descritivas (Colunas Numéricas)")
        st.dataframe(df_filtrado.describe())

    with tab_viz:
        st.header("Visualização Interativa")
        colunas_numericas = df_filtrado.select_dtypes(include=['number']).columns.tolist()
        colunas_categoricas = df_filtrado.select_dtypes(include=['object', 'category']).columns.tolist()
        with st.expander("Gráfico de Barras Inteligente"):
            if colunas_categoricas:
                eixo_x_bar = st.selectbox("Selecione a coluna para o Eixo X", colunas_categoricas, key='bar_x_smart')
                opcoes_y = ["Contagem de Itens"] + colunas_numericas
                eixo_y_bar_selecionado = st.selectbox("Selecione a coluna ou operação para o Eixo Y", opcoes_y, key='bar_y_smart')
                if st.button("Gerar Gráfico de Barras Inteligente"):
                    if eixo_y_bar_selecionado == "Contagem de Itens":
                        dados_plot = df_filtrado[eixo_x_bar].value_counts().reset_index()
                        dados_plot.columns = [eixo_x_bar, 'Contagem']
                        fig_bar = px.bar(dados_plot, x=eixo_x_bar, y='Contagem', title=f'Contagem de Itens por {eixo_x_bar}', template='plotly_dark')
                    else:
                        dados_plot = df_filtrado.groupby(eixo_x_bar)[eixo_y_bar_selecionado].sum().reset_index()
                        fig_bar = px.bar(dados_plot, x=eixo_x_bar, y=eixo_y_bar_selecionado, title=f'Soma de {eixo_y_bar_selecionado} por {eixo_x_bar}', template='plotly_dark')
                    st.plotly_chart(fig_bar, use_container_width=True)

    with tab_grupo:
        st.header("Análise de Grupo (Tabela Dinâmica)")
        if colunas_categoricas:
            colunas_grupo = st.multiselect("Selecione as colunas para agrupar", colunas_categoricas, key='group_cols')
            if colunas_grupo:
                funcao_agregacao = st.selectbox("Selecione a operação", ['Contagem', 'Soma', 'Média'], key='agg_func')
                if funcao_agregacao == 'Contagem':
                    if st.button("Gerar Análise de Grupo"):
                        resumo = df_filtrado.groupby(colunas_grupo).size().reset_index(name='Contagem')
                        st.dataframe(resumo)
                        st.markdown(to_csv_download_link(resumo, "resumo_grupo.csv"), unsafe_allow_html=True)
                else:
                    if colunas_numericas:
                        coluna_numerica = st.selectbox("Selecione a coluna para calcular", colunas_numericas, key='num_col_agg')
                        if st.button("Gerar Análise de Grupo"):
                            if funcao_agregacao == 'Soma':
                                resumo = df_filtrado.groupby(colunas_grupo)[coluna_numerica].sum().reset_index()
                            elif funcao_agregacao == 'Média':
                                resumo = df_filtrado.groupby(colunas_grupo)[coluna_numerica].mean().reset_index()
                            st.dataframe(resumo)
                            st.markdown(to_csv_download_link(resumo, "resumo_grupo.csv"), unsafe_allow_html=True)

    with tab_ia:
        st.header("Insights com Inteligência Artificial")
        st.info("Clique no botão abaixo para gerar um prompt. Copie o prompt gerado e cole no nosso chat para receber insights sobre seus dados.")
        if st.button("Gerar Prompt para Análise de IA"):
            sample_data = df_filtrado.head().to_string()
            data_profile = df_filtrado.dtypes.to_string()
            prompt = f"""Analise os seguintes dados e forneça 3 insights acionáveis. Descreva o perfil dos dados, identifique possíveis problemas de qualidade e sugira 2 visualizações interessantes para criar.

**Perfil das Colunas:**
{data_profile}

**Amostra dos Dados:**
{sample_data}
"""
            st.text_area("Prompt Gerado", prompt, height=300)

    with tab_dados:
        st.header("Dados Completos")
        st.dataframe(df_filtrado)
        st.markdown(to_csv_download_link(df_filtrado, "dados_filtrados.csv"), unsafe_allow_html=True)

else:
    st.info("Aguardando o upload de um conjunto de dados.")