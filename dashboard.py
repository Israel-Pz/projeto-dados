
import streamlit as st
import pandas as pd
import plotly.express as px

def carregar_dados(arquivo_carregado):
    """Carrega os dados de despesas de um arquivo CSV ou Excel."""
    try:
        if arquivo_carregado.name.endswith('.csv'):
            df = pd.read_csv(arquivo_carregado)
        else:
            df = pd.read_excel(arquivo_carregado)
        
        coluna_data = next((col for col in df.columns if 'data' in col.lower()), None)
        coluna_valor = next((col for col in df.columns if 'valor' in col.lower()), None)
        coluna_categoria = next((col for col in df.columns if 'categoria' in col.lower()), None)
        coluna_descricao = next((col for col in df.columns if 'desc' in col.lower()), None)

        if not all([coluna_data, coluna_valor, coluna_categoria, coluna_descricao]):
            st.error("Não foi possível encontrar as colunas 'Data', 'Valor', 'Categoria' e 'Descrição' na sua planilha.")
            return None

        df.rename(columns={
            coluna_data: 'Data',
            coluna_valor: 'Valor',
            coluna_categoria: 'Categoria',
            coluna_descricao: 'Descricao'
        }, inplace=True)

        df['Data'] = pd.to_datetime(df['Data'])
        df['Mês'] = df['Data'].dt.to_period('M').astype(str)
        return df
    except Exception as e:
        st.error(f"Ocorreu um erro ao ler o arquivo: {e}")
        return None

st.set_page_config(layout="wide")

st.title("Dashboard de Controle Financeiro Pessoal")

st.header("1. Faça o upload da sua planilha de despesas")
arquivo_carregado = st.file_uploader("Selecione um arquivo CSV ou Excel", type=["csv", "xlsx"])

if arquivo_carregado is not None:
    df = carregar_dados(arquivo_carregado)

    if df is not None:
        st.header("2. Análise das suas despesas")
        st.sidebar.header("Filtros")
        
        # Filtro por Mês
        mes_selecionado = st.sidebar.selectbox("Selecione o Mês", ["Todos"] + sorted(df['Mês'].unique()))

        # Filtro por Categoria
        categorias_selecionadas = st.sidebar.multiselect("Selecione a Categoria", sorted(df['Categoria'].unique()), default=sorted(df['Categoria'].unique()))

        # Filtro por Descrição
        descricoes_selecionadas = st.sidebar.multiselect("Selecione a Descrição", sorted(df['Descricao'].unique()), default=sorted(df['Descricao'].unique()))

        # Aplicar filtros
        df_filtrado = df.copy()
        if mes_selecionado != "Todos":
            df_filtrado = df_filtrado[df_filtrado['Mês'] == mes_selecionado]
        
        if categorias_selecionadas:
            df_filtrado = df_filtrado[df_filtrado['Categoria'].isin(categorias_selecionadas)]

        if descricoes_selecionadas:
            df_filtrado = df_filtrado[df_filtrado['Descricao'].isin(descricoes_selecionadas)]


        # Resumo de despesas
        st.subheader("Resumo das Despesas")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total de Despesas", f"R$ {df_filtrado['Valor'].sum():.2f}")
        col2.metric("Número de Transações", f"{len(df_filtrado)}")
        if mes_selecionado != "Todos":
            col3.metric("Mês Selecionado", mes_selecionado)

        # Gráficos
        st.subheader("Visualização de Despesas")
        
        col1, col2 = st.columns(2)

        with col1:
            # Gráfico de barras de despesas por categoria
            df_bar = df_filtrado.groupby('Categoria')['Valor'].sum().reset_index().sort_values(by='Valor', ascending=False)
            fig_bar = px.bar(df_bar, 
                             x='Categoria', y='Valor', title='Despesas por Categoria',
                             template='plotly_dark', text_auto='.2s')
            fig_bar.update_traces(textfont_size=12, textangle=0, textposition="outside", cliponaxis=False)
            st.plotly_chart(fig_bar, use_container_width=True)

        with col2:
            # Gráfico de pizza da distribuição de despesas
            fig_pie = px.pie(df_filtrado, names='Categoria', values='Valor', title='Distribuição de Despesas por Categoria',
                             template='plotly_dark')
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_pie, use_container_width=True)

        # Gráfico de linha da evolução das despesas
        st.subheader("Evolução das Despesas ao Longo do Tempo")
        df_line = df.groupby('Mês')['Valor'].sum().reset_index() # Usar df e não df_filtrado para mostrar a evolução completa
        fig_line = px.line(df_line, x='Mês', y='Valor', title='Evolução das Despesas Mensais',
                           template='plotly_dark', markers=True)
        fig_line.update_traces(marker=dict(size=8))
        st.plotly_chart(fig_line, use_container_width=True)

        # Despesas recorrentes
        st.subheader("Despesas Recorrentes")
        contagem_despesas = df['Descricao'].value_counts()
        despesas_recorrentes = contagem_despesas[contagem_despesas > 1].index.tolist()
        df_recorrentes = df[df['Descricao'].isin(despesas_recorrentes)]
        st.dataframe(df_recorrentes)

        # Dados brutos
        st.subheader("Dados Brutos")
        st.dataframe(df_filtrado)
else:
    st.info("Aguardando o upload de uma planilha.")
