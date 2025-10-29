
import pandas as pd

def analisar_despesas(caminho_arquivo_csv):
    """
    Lê uma planilha de despesas, analisa os dados e gera um relatório em Excel.

    Argumentos:
        caminho_arquivo_csv (str): O caminho para o arquivo CSV de despesas.
    """
    try:
        # Ler o arquivo CSV
        df = pd.read_csv(caminho_arquivo_csv)

        # Converter a coluna 'Data' para datetime
        df['Data'] = pd.to_datetime(df['Data'])

        # Extrair o mês e criar a coluna 'Mês'
        df['Mês'] = df['Data'].dt.to_period('M')

        # Calcular o resumo mensal por categoria
        resumo_mensal = df.groupby(['Mês', 'Categoria'])['Valor'].sum().unstack().fillna(0)

        # Identificar despesas recorrentes
        contagem_despesas = df['Descricao'].value_counts()
        despesas_recorrentes = contagem_despesas[contagem_despesas > 1].index.tolist()
        df_recorrentes = df[df['Descricao'].isin(despesas_recorrentes)]

        # Criar o arquivo Excel de saída
        with pd.ExcelWriter('relatorio_financeiro.xlsx', engine='openpyxl') as writer:
            resumo_mensal.to_excel(writer, sheet_name='Resumo_Mensal')
            df_recorrentes.to_excel(writer, sheet_name='Despesas_Recorrentes', index=False)
            df.to_excel(writer, sheet_name='Dados_Originais', index=False)

        print("Relatório financeiro 'relatorio_financeiro.xlsx' gerado com sucesso!")

    except FileNotFoundError:
        print(f"Erro: O arquivo '{caminho_arquivo_csv}' não foi encontrado.")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")

if __name__ == "__main__":
    analisar_despesas('despesas.csv')
