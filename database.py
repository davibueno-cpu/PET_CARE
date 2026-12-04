import os

import pymysql


def obter_conexao():
    # Os valores padrão são os do XAMPP (usuário root sem senha).
    # Se o MySQL for outro, dá para trocar pelas variáveis de ambiente
    # sem mexer no código, por exemplo: DB_PASSWORD=minhasenha
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "ceub123456"),
        database=os.getenv("DB_NAME", "petcare"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
