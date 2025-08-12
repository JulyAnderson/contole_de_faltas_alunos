import pandas as pd
import re

def organizar_dados_de_faltas(df_original: pd.DataFrame) -> pd.DataFrame:
    """
    Organiza um DataFrame de faltas de um formato amplo para um formato longo.

    Args:
        df_original: O DataFrame do Pandas já carregado, no formato original.

    Returns:
        Um DataFrame do Pandas organizado.
    """
    # Cria uma cópia para não alterar o DataFrame original
    df = df_original.copy()
    
    # Identifica as colunas que são fixas (identificadoras)
    colunas_id = ['disciplina', 'turma']
    
    # Identifica as colunas que serão transformadas (as de faltas)
    colunas_faltas = [col for col in df.columns if str(col).startswith('Dias de Faltas:')]

    # Usa 'melt' para transformar as colunas de faltas em linhas
    df_melted = df.melt(
        id_vars=colunas_id,
        value_vars=colunas_faltas,
        var_name='coluna_aluno',
        value_name='datas_faltas'
    )

    # Remove linhas que não têm datas de falta registradas
    df_melted.dropna(subset=['datas_faltas'], inplace=True)
    
    # Extrai o número do aluno, ex: de "Dias de Faltas: [nº1]" para "1"
    df_melted['numero_aluno'] = df_melted['coluna_aluno'].str.extract(r'\[nº(\d+)\]').astype(int)

    # Divide strings com múltiplas datas (ex: "23/07, 24/07") em listas
    df_melted['datas_faltas'] = df_melted['datas_faltas'].str.split(',\s*') # Usa regex para separar por vírgula e espaços

    # Cria uma nova linha para cada data na lista
    df_organizado = df_melted.explode('datas_faltas')
    
    # Limpa espaços em branco extras
    df_organizado['datas_faltas'] = df_organizado['datas_faltas'].str.strip()

    # Converte a data para o formato datetime (assumindo o ano de 2025)
    # O 'coerce' transforma datas inválidas em NaT (Not a Time)
    df_organizado['data_falta'] = pd.to_datetime(df_organizado['datas_faltas'] + '/2025', format='%d/%m/%Y', errors='coerce')
    
    # Remove qualquer linha que não pôde ser convertida para uma data válida
    df_organizado.dropna(subset=['data_falta'], inplace=True)

    # Seleciona e reordena as colunas finais
    df_final = df_organizado[['disciplina', 'turma', 'numero_aluno', 'data_falta']]

    # Ordena os dados para melhor visualização
    df_final = df_final.sort_values(by=['disciplina', 'turma', 'numero_aluno', 'data_falta']).reset_index(drop=True)

    return df_final


# %%
def listar_faltas_aluno(df_organizado: pd.DataFrame, numero_do_aluno: int) -> pd.DataFrame:
    """
    Filtra um DataFrame de faltas para listar todas as ausências de um aluno específico.

    Args:
        df_organizado: Um DataFrame já no formato longo (organizado).
        numero_do_aluno: O número do aluno a ser pesquisado.

    Returns:
        Um DataFrame contendo a lista de faltas para o aluno especificado.
    """
    # Filtra o DataFrame para encontrar todas as entradas do aluno
    faltas_do_aluno = df_organizado[df_organizado['numero_aluno'] == numero_do_aluno].copy()
    
    # Ordena as faltas por data
    faltas_do_aluno.sort_values(by='data_falta', inplace=True)
    
    return faltas_do_aluno.reset_index(drop=True)


def contar_faltas_por_disciplina_aluno(df_organizado: pd.DataFrame) -> pd.DataFrame:
    """
    Agrupa e conta o número de faltas de cada aluno por disciplina.

    Args:
        df_organizado: Um DataFrame já no formato longo (organizado).

    Returns:
        Um DataFrame com o total de faltas por disciplina e por aluno,
        ordenado do maior para o menor número de faltas.
    """
    # Agrupa por 'disciplina' e 'numero_aluno' e conta o número de ocorrências.
    contagem_faltas = df_organizado.groupby(['disciplina', 'turma', "numero_aluno"]).size()
    
    # Converte a Series resultante em um DataFrame e nomeia a nova coluna.
    df_agrupado = contagem_faltas.reset_index(name='total_de_faltas')
    
    # Ordena o resultado pelo total de faltas, em ordem decrescente.
    df_agrupado_sorted = df_agrupado.sort_values(by='total_de_faltas', ascending=False)
    
    return df_agrupado_sorted.reset_index(drop=True)