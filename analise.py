# %% [markdown]
# # Análise de Dados de uma Planilha Google
# Este script se conecta a uma planilha, carrega os dados e realiza uma análise inicial.

# %%
# 1. Importando as bibliotecas necessárias
import pandas as pd
import gspread
import numpy as np
from utils import organizar_dados_de_faltas, listar_faltas_aluno, contar_faltas_por_disciplina_aluno

# %%
# 2. Autenticação e Conexão com a Planilha
# Define o escopo de permissões que nosso script terá.
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Aponta para o arquivo JSON com as credenciais.
CREDS_FILE = 'credentials.json'

# Autentica usando a conta de serviço.
sa = gspread.service_account(filename=CREDS_FILE, scopes=SCOPES)
spreadsheet = sa.open('ALUNOS - julho/2025')
worksheet = spreadsheet.worksheet('Respostas ao formulário')

# %%
# 3. Carregando os dados para um DataFrame do Pandas
# Extrai todos os registros da planilha.
# gspread retorna uma lista de dicionários, onde cada dicionário é uma linha.
data = worksheet.get_all_records()

# Converte a lista de dicionários em um DataFrame do Pandas.
df = pd.DataFrame(data)
df.drop(columns='Carimbo de data/hora', inplace=True)
colunas = {
    "Selecione uma opção": "disciplina",
    "Selecione a Turma": "turma"
}

df.rename(columns=colunas, inplace=True)
# %%
df = organizar_dados_de_faltas(df)

# %%
# 1. Carregue o arquivo com os dados já organizados
try:
      
    # 2. Chame a função para agrupar e contar as faltas
    df_agrupado = contar_faltas_por_disciplina_aluno(df)
    
    # 3. Salva o novo DataFrame em um arquivo CSV
    df_agrupado.to_csv('faltas_agrupadas_por_disciplina_aluno.csv', index=False)
    
    # 4. Exiba o resultado
    print("--- Total de Faltas por Disciplina e por Aluno ---")
    print("(os 20 maiores registros de faltas)")
    print(df_agrupado.head(20))
    print("\nOs dados agrupados foram salvos no arquivo 'faltas_agrupadas_por_disciplina_aluno.csv'.")

except FileNotFoundError:
    print("Erro: O arquivo 'faltas_organizadas.csv' não foi encontrado.")
# %%
worksheet = spreadsheet.worksheet('atestados')
data = worksheet.get_all_records()
df2 = pd.DataFrame(data)
df2.drop(columns="nome", inplace=True)
df2['Atestado_Limpo'] = df2['Inicio do Atestado'].str.strip()
df2['Atestado_Limpo'].replace('', np.nan, inplace=True)
df2 = df2.dropna(subset=['Atestado_Limpo'])
df2.drop(columns="Inicio do Atestado", inplace= True)
df2['Atestado_Limpo'] = pd.to_datetime(df2['Atestado_Limpo'] + '/2025', format="%d/%m/%Y", errors='coerce')
def gerar_periodo_atestado(row):
    try:
        num_dias = int(row['Quantidade de dias de Atestado'])
        if num_dias < 1:
            num_dias = 1
        return pd.date_range(start=row['Atestado_Limpo'], periods=num_dias, freq='D')
    except (ValueError, TypeError):
        # Se der erro, aplica a regra de repetir o dia de início
        return pd.date_range(start=row['Atestado_Limpo'], periods=1, freq='D')
    
df2['dias de atestados'] = df2.apply(gerar_periodo_atestado, axis=1)

df_explodido = df2.explode('dias de atestados').reset_index()

# %%
# --- 1. Carregar e Preparar o DataFrame de FALTAS ---
try:
    df_faltas = df
    # Limpeza básica do DataFrame de faltas
    df_faltas['data_falta'] = pd.to_datetime(df_faltas['data_falta'])
    df_faltas['numero_aluno'] = df_faltas['numero_aluno'].astype(int)
    df_faltas['turma'] = df_faltas['turma'].astype(str).str.strip()
except FileNotFoundError:
    print("Erro: 'dias_de_falta.csv' não encontrado.")
    exit()


# --- 2. Carregar e Preparar o DataFrame de ATESTADOS (JUSTIFICATIVAS) ---
try:
    df_atestados = df_explodido
    
    # Função robusta que já criamos
    def gerar_periodo_atestado(row):
        try:
            num_dias = int(row['Quantidade de dias de Atestado'])
            if num_dias < 1: num_dias = 1
            return pd.date_range(start=row['Atestado_Limpo'], periods=num_dias, freq='D')
        except (ValueError, TypeError):
            return pd.date_range(start=row['Atestado_Limpo'], periods=1, freq='D')

    # Limpeza e transformação do DataFrame de atestados
    df_atestados['Atestado_Limpo'] = pd.to_datetime(df_atestados['Atestado_Limpo'], errors='coerce')
    df_atestados.dropna(subset=['Atestado_Limpo'], inplace=True)
    
    df_atestados['dias de atestados'] = df_atestados.apply(gerar_periodo_atestado, axis=1)
    
    # Explodir para ter um dia de atestado por linha
    df_justificados_explodido = df_atestados.explode('dias de atestados')

    # Renomear colunas para a junção
    colunas_para_renomear = {
        'Turma': 'turma',
        'nº do aluno': 'numero_aluno',
        'dias de atestados': 'data_falta'
    }
    df_justificados_explodido.rename(columns=colunas_para_renomear, inplace=True)

    # Remover colunas duplicadas ANTES da conversão
    df_justificados_explodido = df_justificados_explodido.loc[:, ~df_justificados_explodido.columns.duplicated()]

    # Agora converta para datetime
    df_justificados_explodido['data_falta'] = pd.to_datetime(df_justificados_explodido['data_falta'])
    df_justificados_explodido['numero_aluno'] = df_justificados_explodido['numero_aluno'].astype(int)
    df_justificados_explodido['turma'] = df_justificados_explodido['turma'].astype(str).str.strip()

    # Remover colunas duplicadas
    df_justificados_explodido = df_justificados_explodido.loc[:, ~df_justificados_explodido.columns.duplicated()]

except FileNotFoundError:
    print("Erro: 'dias_justificados.csv' não encontrado.")
    exit()


# --- 3. Comparação Correta usando pd.merge ---
# Juntando o DataFrame de FALTAS com o de JUSTIFICATIVAS
colunas_chave = ['turma', 'numero_aluno', 'data_falta']
df_comparacao = pd.merge(
    left=df,
    right=df_explodido, # <--- DataFrame correto aqui
    on=colunas_chave,
    how='left',
    indicator=True
)


# --- 4. Apresentação dos Resultados ---
faltas_justificadas = df_comparacao[df_comparacao['_merge'] == 'both']
faltas_nao_justificadas = df_comparacao[df_comparacao['_merge'] == 'left_only']

print(f"Total de faltas registradas: {len(df_faltas)}")
print(f"Total de dias de atestado válidos (após explodir): {len(df_justificados_explodido)}")
print("-" * 50)
print(f"Número de faltas que FORAM justificadas por atestado: {len(faltas_justificadas)}")
print(f"Número de faltas que NÃO foram justificadas: {len(faltas_nao_justificadas)}")
print("-" * 50)

if not faltas_justificadas.empty:
    print("\n--- Amostra de Faltas Que Foram Justificadas ---")
    # Agora as colunas 'nome', 'disciplina', e 'observações' existem!
    colunas_exibicao = [
        'turma', 'numero_aluno', 'nome', 'disciplina', 
        'data_falta', 'observações'
    ]
    # Usamos .loc para evitar erros e selecionar apenas as colunas que existem no resultado
    colunas_para_mostrar = [col for col in colunas_exibicao if col in faltas_justificadas.columns]
    print(faltas_justificadas[colunas_para_mostrar].head())
else:
    print("Nenhuma falta registrada correspondeu a um dia de atestado.")
# %%
# Agrupar e contar as faltas não justificadas
agrupado = faltas_nao_justificadas.groupby(
    ['disciplina', 'turma', 'numero_aluno']
).size().reset_index(name='quantidade_faltas')

agrupado = agrupado.sort_values(by='quantidade_faltas', ascending=False)    

print(agrupado)

# %%
import pdfplumber
import re
from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

# Configuração de logging (opcional, mas útil)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def extract_student_data_from_pdf(pdf_path: str) -> pd.DataFrame:
    """
    Extrai dados de alunos de um arquivo PDF.

    Args:
        pdf_path: Caminho para o arquivo PDF.

    Returns:
        DataFrame com dados dos alunos, ou um DataFrame vazio se houver erro
        ou nenhum dado encontrado.
    """
    if not Path(pdf_path).exists():
        logger.error(f"Arquivo PDF não encontrado: {pdf_path}")
        return pd.DataFrame()

    logger.info(f"Extraindo dados do PDF: {pdf_path}")

    HEADERS = ["No.", "Student", "Phone", "Contact", "Relationship", "Email", "Class"]
    TABLE_SETTINGS = {
        "vertical_strategy": "lines",
        "horizontal_strategy": "text",
        "snap_tolerance": 4,
    }

    records = []
    current_record = {}
    current_class = "Não identificada"

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                # Extrai classe da página
                page_text = page.extract_text()
                if page_text:
                    match = re.search(r'Classe:\s*([\wº-]+)', page_text)
                    if match:
                         # Formata nome da classe (lógica da classe original)
                        class_name = match.group(1).strip()
                        match_formatted = re.match(r'(\d+)[º]?-([A-Z])', class_name)
                        if match_formatted:
                            year, grade = match_formatted.groups()
                            found_class = f"{year}º Ano {grade}"
                        else:
                             match_special = re.match(r'([A-Z]+)-([A-Z])', class_name)
                             if match_special:
                                special_class, grade = match_special.groups()
                                found_class = f"{special_class} {grade}"
                             else:
                                found_class = class_name

                        if current_record:
                            records.append(current_record)
                            current_record = {}
                        current_class = found_class


                # Processa tabelas
                tables = page.extract_tables(TABLE_SETTINGS)
                for table in tables:
                    for row in table[1:]:  # Pula cabeçalho
                        cleaned_row = [str(cell) if cell else '' for cell in row]

                        if cleaned_row and cleaned_row[0].strip():
                            # Novo registro
                            if current_record:
                                records.append(current_record)

                            current_record = {h: '' for h in HEADERS}
                            current_record['Class'] = current_class

                            for i, header in enumerate(HEADERS[:-1]):
                                if i < len(cleaned_row):
                                    current_record[header] = cleaned_row[i].replace('\n', ' ')

                        elif current_record:
                            # Continuação do registro
                            for i, header in enumerate(HEADERS[1:-1]):
                                if (i + 1) < len(cleaned_row):
                                    current_record[header] += ' ' + cleaned_row[i + 1].replace('\n', ' ')

        if current_record:
            records.append(current_record)

        if not records:
            logger.warning("Nenhum registro encontrado no PDF")
            return pd.DataFrame(columns=HEADERS)

        df = pd.DataFrame(records)

        # Limpa dados dos alunos (lógica da classe original)
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].str.replace(r'\s+', ' ', regex=True).str.strip()

        logger.info(f"Dados extraídos: {len(df)} alunos")
        return df

    except Exception as e:
        logger.error(f"Erro ao extrair dados do PDF: {str(e)}")
        return pd.DataFrame()

pdf_file_path = 'telefones.pdf' # Substitua pelo caminho correto do seu PDF
student_info_df = extract_student_data_from_pdf(pdf_file_path)

# %%
# Remover registros onde 'No.' é igual a 'Nº'
student_info_df = student_info_df[student_info_df['No.'] != 'Nº']

# Agora converta para inteiro (se necessário)
student_info_df['No.'] = pd.to_numeric(student_info_df['No.'], errors='coerce')
student_info_df = student_info_df.dropna(subset=['No.'])
# Garantir que 'No.' seja inteiro
student_info_df['No.'] = student_info_df['No.'].astype(int)

# Juntar agrupado com student_info_df
agrupado_com_info = pd.merge(
    agrupado,
    student_info_df,
    left_on=['turma', 'numero_aluno'],
    right_on=['Class', 'No.'],
    how='left'
)
# %%
import re

def format_whatsapp_numbers(contact):
    # Separa por '|'
    numbers = str(contact).split('|')
    formatted = []
    for num in numbers:
        digits = re.sub(r'\D', '', num)
        # Adiciona +55 se for número brasileiro com 11 dígitos
        if len(digits) == 11:
            formatted.append(f'+55{digits}')
        elif len(digits) == 13 and digits.startswith('55'):
            formatted.append(f'+{digits}')
        # Ignora números inválidos
    return ','.join(formatted)

agrupado_com_info['Contact'] = agrupado_com_info['Contact'].apply(format_whatsapp_numbers)

# %%
# Filtros mínimos por disciplina
minimos = {
    "PEBI": 5,
    "Ed. Fisica": 3,
    "Ingles": 3
}

# Filtrar conforme o mínimo de cada disciplina
filtro_personalizado = agrupado_com_info[
    agrupado_com_info.apply(
        lambda row: row['quantidade_faltas'] >= minimos.get(row['disciplina'], 0),
        axis=1
    )
]

# %%
