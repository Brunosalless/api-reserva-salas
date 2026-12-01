# API de Reservas de salas 

Uma api para reservas de sala, pode ser usada pra gerenciar quem pode usar cada sala e em qual horario pode ser usada e muito boa para professores em universidades 

## Tecnologias

- Python 3.11.9
- FastAPI
- uvicorne app.main:app
- SQLite (arquivo local) - biblioteca que se comunica com o phyton e a SQLAlchemy==2.1.8 e a configura~
ao ainda ira ser emplementada 

## Como rodar o projeto

1. Clone o repositório e entre na pasta:

```
git clone <url do repositório>
cd <nome da pasta>
```

2. Crie e ative o ambiente virtual (no PowerShell):

```
"caminho da sua pasta\venv\Scripts\Activate.ps1"
```

3. Instale as dependências:

```
pip install -r requirements.txt
```

4. Copie o `.env.example` para `.env` e preencha os valores. O .env nao pode ir de jeito nenhum para o git porque e onde entra as credenciais mais importantes do projeto com o token e a senha do banco de dados que sao as informações mais importantes do projeto

5. Suba o servidor:

```
uvicorn app.main:app
```

6. Abra `<endereço>/docs` para ver a documentação automática. Voce vera o Sweeguer basicamente onde voce ve as rotas e requisissoes HTTP funcionando 

## Estrutura de pastas

| Pasta / arquivo | Para que serve |
| --- | --- |
| `app/` | E onde fica o codigo principal do projeto  |
| `app/main.py` | E o arquivo principal onde fica responsavel por iniciar o FastAPI e para registrar oss routers  |
| `app/database.py` | Responsavel para a configuração do banco de dados e para as configurações necessarias para acessar o banco  |
| `app/models/` | onde ficam os modelos que serao introduzidos no banco de dados  |
| `app/schemas/` | serve para validar os dados recebidos pelos schemas e definir o formato de resposta da api |
| `app/routers/` | Onde ficam as rotas da api organizadas por funcionalidade |
| `app/core/` | COnfigurações principais entram aqui, como variaveis de ambiente e configurações de segurança e de autenticação |
| `tests/` | Testes para rodarem na aplicação para ver se as funcionalidades do projeto estao funcionando corretamente |
| `requirements.txt` | Lista de bibliotecas necessario para gerar o projeto e instalar em qualquer maquin  |
| `.env.example` | E necessario para mostrar os nomes das variaveis de ambiente para configurar a aplicação |

## Módulo de segurança

As funções de `app.core.security` atendem ao cadastro, ao login e à autorização.

### Configuração do JWT

Preencha as variáveis abaixo no `.env` ou no ambiente do processo. Para gerar uma chave aleatória para `HS256`, execute `python -c "import secrets; print(secrets.token_urlsafe(32))"` e guarde a saída em `SECRET_KEY`.

| Variável | Valor |
| --- | --- |
| `SECRET_KEY` | Chave obrigatória para assinar e validar os tokens. Use pelo menos 32 bytes para `HS256`, 48 para `HS384` ou 64 para `HS512`. |
| `ALGORITHM` | Algoritmo de assinatura. O padrão é `HS256`. Também aceita `HS384` e `HS512`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token em minutos, como um inteiro positivo. O padrão é 60. |

### Funções disponíveis

| Função | Parâmetros, retorno e erros |
| --- | --- |
| `hash_password(password: str) -> str` | Recebe a senha em texto e retorna o hash bcrypt com salt aleatório. Levanta `ValueError` se a senha não puder ser codificada em UTF-8 ou exceder 72 bytes nessa codificação. |
| `verify_password(password: str, hashed_password: str) -> bool` | Recebe a senha informada e o hash salvo. Retorna `True` se corresponderem e `False` em caso de divergência, hash inválido ou senha incompatível com os limites de codificação e tamanho. |
| `create_access_token(user_id: int) -> str` | Recebe o ID inteiro positivo do usuário e retorna um JWT assinado. O token contém `sub` com o ID em texto decimal, `iat` com o instante de emissão e `exp` com a expiração. Levanta `ValueError` se o ID for inválido e `RuntimeError` se a configuração do JWT for inválida. |
| `decode_access_token(token: str) -> dict` | Recebe o JWT e retorna seu payload após validar assinatura, expiração e campos obrigatórios. Levanta `jwt.InvalidTokenError` quando o token é inválido e sua subclasse `jwt.ExpiredSignatureError` quando está expirado. Configuração inválida levanta `RuntimeError`. |

### Exemplos de integração

```python
from jwt import InvalidTokenError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

# Cadastro (#9). Salve o valor no campo User.senha_hash.
senha_hash = hash_password(senha_informada)

# Login (#10). Após buscar o usuário, valide a senha antes de emitir o token.
if verify_password(senha_informada, usuario.senha_hash):
    token = create_access_token(usuario.id)

# Autorização (#11). Valide o token antes de buscar o usuário pelo ID.
try:
    payload = decode_access_token(token_recebido)
except InvalidTokenError:
    # A camada HTTP deve responder com 401.
    usuario_id = None
else:
    usuario_id = int(payload["sub"])
```

## Equipe

- Bruno Candido Salles ([@Brunosalless](https://github.com/Brunosalless))
- Pedro Henrique Carneiro da Silva ([@PedroCarneiro-sheep](https://github.com/PedroCarneiro-sheep))
- Thyago Barbosa Afonso ([@Thyago-afonso](https://github.com/Thyago-afonso))
- João Victor Costa Silva ([@jv-cos](https://github.com/jv-cos))

