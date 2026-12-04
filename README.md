# PetCare API (Trabalho 2, FastAPI)

API REST da clínica veterinária PetCare, com tutores e pets. É a mesma API do Trabalho 1, agora feita em Python com FastAPI e PyMySQL (sem ORM). Qualquer pessoa pode consultar os dados. Cadastrar, alterar e excluir só funciona com o token de um funcionário.

## Integrantes

- Kailan
- (nome do integrante 2)
- (nome do integrante 3)

## Como rodar

Precisa do Python 3.10 ou mais novo e de um MySQL ligado (no XAMPP, o módulo MySQL).

1. Rode o banco.sql. Dá para importar pelo phpMyAdmin (aba Importar) ou pelo terminal:

```
mysql -u root < banco.sql
```

2. Crie o ambiente virtual e instale os pacotes:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

No Linux e no Mac, o segundo comando é `source .venv/bin/activate`.

3. Inicie a API:

```
fastapi dev main.py
```

A API fica em http://127.0.0.1:8000 e a documentação automática em http://127.0.0.1:8000/docs.

A conexão com o banco usa o root sem senha, que é o padrão do XAMPP. Se o MySQL for diferente, não precisa mexer no código: é só definir as variáveis de ambiente DB_HOST, DB_PORT, DB_USER, DB_PASSWORD e DB_NAME antes de iniciar a API (por exemplo, `set DB_PASSWORD=minhasenha` no Windows).

## Usuário de teste

- e-mail: funcionario@petcare.com
- senha: petcare123

Para usar as rotas protegidas, faça o POST /login, copie o token da resposta e mande no cabeçalho `Authorization: Bearer <token>`. No /docs dá para clicar no botão Authorize e colar o token uma vez só. O token vale 2 horas.

## Testando as rotas

O arquivo requisicoes.http tem uma requisição para cada rota, com os casos de erro (401, 404, 409 e 422). Ele foi feito para a extensão REST Client do VS Code. O melhor é rodar de cima para baixo: o login vem primeiro e guarda o token, e o logout fica no final porque apaga o token. As requisições que criam coisas também apagam o que criaram, então dá para rodar o arquivo de novo sem rodar o banco.sql.

## Regra para excluir tutores

Não dá para excluir um tutor que ainda tem pets cadastrados. Nesse caso a API responde 409 com a mensagem "Não é possível excluir: o tutor ainda tem pets cadastrados". Escolhemos assim para não apagar os pets sem querer. Para excluir o tutor, primeiro exclui os pets dele (DELETE /pets/{pet_id}) ou passa eles para outro tutor (PUT /pets/{pet_id}).

No banco, isso é a chave estrangeira de pets com ON DELETE RESTRICT. A API pega o erro 1451 do MySQL e troca por 409.

## Comparação entre as versões PHP e Python

As duas versões têm o mesmo banco, as mesmas rotas e as mesmas regras, então a diferença está em quanto código cada uma pede. No PHP o roteador era manual: a gente lia o método e o caminho da URL e decidia na mão qual função chamar, e cada validação (tamanho do nome, e-mail, espécie, peso, data) era um if com a mensagem de erro escrita à mão. No FastAPI o decorador em cima da função já resolve a rota e converte o id para inteiro, e a validação ficou nos modelos Pydantic, que respondem 422 sozinhos quando o corpo está errado. A verificação do token também ficou mais simples, porque virou uma função só (exigir_token) que as rotas protegidas recebem com Depends, sem repetir o código em cada rota. Ainda ganhamos a documentação em /docs, com o botão Authorize para testar pelo navegador. Em compensação, o Python deu mais trabalho para preparar o ambiente (venv, pip, requirements.txt) e para aprender Pydantic e Depends. O SQL continuou igual: nas duas versões ele é escrito na mão, e ainda precisamos traduzir os erros 1062 e 1452 do MySQL para 409 e 422.

## Arquivos

- main.py: as rotas e a verificação do token
- schemas.py: os modelos Pydantic de tutor, pet e login
- database.py: a conexão com o MySQL
- banco.sql: cria o banco, as tabelas e os dados de exemplo
- requisicoes.http: as requisições de teste
- requirements.txt: os pacotes que a API usa
