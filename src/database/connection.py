"""conexao com o postgresql

as credenciais vem do arquivo .env
o search_path faz as consultas usarem o schema administracao_condominios,
entao da pra escrever so morador em vez de administracao_condominios.morador
"""
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "postgres"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "admin"),
        options="-c search_path=administracao_condominios",
    )