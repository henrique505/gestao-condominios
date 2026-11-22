"""recria o banco rodando os scripts sql da pasta database em ordem

uso na raiz do projeto
    python setup_banco.py            recria o schema e roda os scripts na ordem dos numeros
    python setup_banco.py --basico   carrega tambem o database/dados_basicos.sql

cuidado, o schema administracao_condominios e apagado e criado de novo
o --basico so serve enquanto nao existe o seed do grupo (03_populate_data.sql)

"""
import os
import re
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent
load_dotenv(RAIZ / ".env")

SCHEMA = "administracao_condominios"


def conectar():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "postgres"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "admin"),
        options=f"-c search_path={SCHEMA}",
    )


def tem_comando(sql):
    """false se o arquivo estiver vazio ou so com comentarios"""
    sem_blocos = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    return any(
        linha.strip() and not linha.strip().startswith("--")
        for linha in sem_blocos.splitlines()
    )


def main():
    scripts = sorted(RAIZ.glob("database/[0-9][0-9]_*.sql"))
    if "--basico" in sys.argv:
        scripts.append(RAIZ / "database" / "dados_basicos.sql")

    try:
        con = conectar()
    except Exception as erro:
        print(f"Nao foi possivel conectar ao PostgreSQL: {erro}")
        print("Confira se o PostgreSQL esta instalado e rodando e se o .env esta correto.")
        sys.exit(1)

    try:
        # tudo na mesma transacao, se um script falhar nada muda
        with con:
            with con.cursor() as cur:
                print(f"Apagando o schema {SCHEMA} (se existir)...")
                cur.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
                for arquivo in scripts:
                    sql = arquivo.read_text(encoding="utf-8")
                    if not tem_comando(sql):
                        print(f"Pulando {arquivo.name} (vazio, ainda sem comandos)...")
                        continue
                    print(f"Executando {arquivo.name}...")
                    cur.execute(sql)
        print("Banco criado com sucesso.")
    except Exception as erro:
        print(f"Erro ao executar os scripts: {erro}")
        sys.exit(1)
    finally:
        con.close()


if __name__ == "__main__":
    main()