import secrets

import bcrypt
import pymysql
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import obter_conexao
from schemas import Especie, LoginSchema, PetCreate, TokenResponse, TutorCreate

app = FastAPI(title="PetCare API", docs_url="/")

bearer = HTTPBearer(auto_error=False)

# Usado no GET /pets/{pet_id} e no retorno do PUT /pets/{pet_id}
SQL_PET_COM_TUTOR = """
    SELECT p.id, p.nome, p.especie, p.raca, p.data_nascimento, p.peso_kg,
           p.tutor_id, t.nome AS nome_tutor
    FROM pets p
    JOIN tutores t ON t.id = p.tutor_id
    WHERE p.id = %s
"""


def traduzir_erro_mysql(erro):
    # 1062: valor repetido (e-mail)
    # 1452: chave estrangeira que não existe (tutor_id)
    # 1451: não dá para apagar, outra tabela ainda usa o registro
    codigo = erro.args[0]
    if codigo == 1062:
        return HTTPException(status_code=409, detail="Já existe um tutor com esse e-mail")
    if codigo == 1452:
        return HTTPException(status_code=422, detail="O tutor_id informado não existe")
    if codigo == 1451:
        return HTTPException(
            status_code=409,
            detail="Não é possível excluir: o tutor ainda tem pets cadastrados",
        )
    return erro


# --- SEGURANÇA ---


def exigir_token(credenciais: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credenciais is None:
        raise HTTPException(status_code=401, detail="Token não informado")

    token = credenciais.credentials

    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT id FROM tokens WHERE token = %s AND expira_em > NOW()",
            (token,),
        )
        registro = cursor.fetchone()
    finally:
        conexao.close()

    if registro is None:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    return token


def senha_confere(senha, senha_hash):
    senha_bytes = senha.encode()
    # o bcrypt só aceita até 72 bytes, então uma senha maior nunca é a certa
    if len(senha_bytes) > 72:
        return False
    return bcrypt.checkpw(senha_bytes, senha_hash.encode())


@app.post("/login", response_model=TokenResponse)
def login(dados: LoginSchema):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT id, senha_hash FROM usuarios WHERE email = %s",
            (dados.email,),
        )
        usuario = cursor.fetchone()

        # mesma mensagem para e-mail errado e para senha errada
        if usuario is None or not senha_confere(dados.senha, usuario["senha_hash"]):
            raise HTTPException(status_code=401, detail="Credenciais inválidas")

        token = secrets.token_hex(32)
        cursor.execute(
            "INSERT INTO tokens (usuario_id, token, expira_em) "
            "VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 2 HOUR))",
            (usuario["id"], token),
        )
        conexao.commit()

        cursor.execute("SELECT expira_em FROM tokens WHERE token = %s", (token,))
        expira_em = cursor.fetchone()["expira_em"]
    finally:
        conexao.close()

    return {"token": token, "tipo": "Bearer", "expira_em": str(expira_em)}


@app.post("/logout", status_code=204)
def logout(token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("DELETE FROM tokens WHERE token = %s", (token,))
        conexao.commit()
    finally:
        conexao.close()


# --- TUTORES ---


@app.get("/tutores")
def listar_tutores():
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT id, nome, telefone, email FROM tutores ORDER BY id")
        tutores = cursor.fetchall()
    finally:
        conexao.close()

    return {"total": len(tutores), "tutores": tutores}


@app.get("/tutores/{tutor_id}")
def buscar_tutor(tutor_id: int):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT id, nome, telefone, email FROM tutores WHERE id = %s",
            (tutor_id,),
        )
        tutor = cursor.fetchone()
    finally:
        conexao.close()

    if tutor is None:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return tutor


@app.get("/tutores/{tutor_id}/pets")
def listar_pets_do_tutor(tutor_id: int):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT id FROM tutores WHERE id = %s", (tutor_id,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Tutor não encontrado")

        cursor.execute(
            "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
            "FROM pets WHERE tutor_id = %s ORDER BY id",
            (tutor_id,),
        )
        pets = cursor.fetchall()
    finally:
        conexao.close()

    return {"total": len(pets), "pets": pets}


@app.post("/tutores", status_code=201)
def cadastrar_tutor(tutor: TutorCreate, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO tutores (nome, telefone, email) VALUES (%s, %s, %s)",
            (tutor.nome, tutor.telefone, tutor.email),
        )
        conexao.commit()
        novo_id = cursor.lastrowid
    except pymysql.err.IntegrityError as erro:
        raise traduzir_erro_mysql(erro)
    finally:
        conexao.close()

    return {"id": novo_id}


@app.put("/tutores/{tutor_id}")
def atualizar_tutor(tutor_id: int, tutor: TutorCreate, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "UPDATE tutores SET nome = %s, telefone = %s, email = %s WHERE id = %s",
            (tutor.nome, tutor.telefone, tutor.email, tutor_id),
        )
        conexao.commit()

        cursor.execute(
            "SELECT id, nome, telefone, email FROM tutores WHERE id = %s",
            (tutor_id,),
        )
        tutor_alterado = cursor.fetchone()
    except pymysql.err.IntegrityError as erro:
        raise traduzir_erro_mysql(erro)
    finally:
        conexao.close()

    if tutor_alterado is None:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return tutor_alterado


@app.delete("/tutores/{tutor_id}", status_code=204)
def excluir_tutor(tutor_id: int, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("DELETE FROM tutores WHERE id = %s", (tutor_id,))
        conexao.commit()
        apagados = cursor.rowcount
    except pymysql.err.IntegrityError as erro:
        raise traduzir_erro_mysql(erro)
    finally:
        conexao.close()

    if apagados == 0:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")


# --- PETS ---


@app.get("/pets")
def listar_pets(especie: Especie | None = None):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        if especie is None:
            cursor.execute(
                "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
                "FROM pets ORDER BY id"
            )
        else:
            cursor.execute(
                "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
                "FROM pets WHERE especie = %s ORDER BY id",
                (especie,),
            )
        pets = cursor.fetchall()
    finally:
        conexao.close()

    return {"total": len(pets), "pets": pets}


@app.get("/pets/{pet_id}")
def buscar_pet(pet_id: int):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(SQL_PET_COM_TUTOR, (pet_id,))
        pet = cursor.fetchone()
    finally:
        conexao.close()

    if pet is None:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet


@app.post("/pets", status_code=201)
def cadastrar_pet(pet: PetCreate, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO pets (nome, especie, raca, data_nascimento, peso_kg, tutor_id) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (pet.nome, pet.especie, pet.raca, pet.data_nascimento, pet.peso_kg, pet.tutor_id),
        )
        conexao.commit()
        novo_id = cursor.lastrowid
    except pymysql.err.IntegrityError as erro:
        raise traduzir_erro_mysql(erro)
    finally:
        conexao.close()

    return {"id": novo_id}


@app.put("/pets/{pet_id}")
def atualizar_pet(pet_id: int, pet: PetCreate, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "UPDATE pets SET nome = %s, especie = %s, raca = %s, data_nascimento = %s, "
            "peso_kg = %s, tutor_id = %s WHERE id = %s",
            (pet.nome, pet.especie, pet.raca, pet.data_nascimento, pet.peso_kg, pet.tutor_id, pet_id),
        )
        conexao.commit()

        cursor.execute(SQL_PET_COM_TUTOR, (pet_id,))
        pet_alterado = cursor.fetchone()
    except pymysql.err.IntegrityError as erro:
        raise traduzir_erro_mysql(erro)
    finally:
        conexao.close()

    if pet_alterado is None:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet_alterado


@app.delete("/pets/{pet_id}", status_code=204)
def excluir_pet(pet_id: int, token: str = Depends(exigir_token)):
    conexao = obter_conexao()
    try:
        cursor = conexao.cursor()
        cursor.execute("DELETE FROM pets WHERE id = %s", (pet_id,))
        conexao.commit()
        apagados = cursor.rowcount
    finally:
        conexao.close()

    if apagados == 0:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
