# Sistema de Administração de Condomínios

Projeto final da disciplina **CIC0097 — Bancos de Dados**.

## Sobre o Projeto

O Sistema de Administração de Condomínios é uma aplicação web desenvolvida para gerenciar, de forma centralizada, múltiplos condomínios administrados por uma mesma empresa.

O objetivo é garantir a integridade referencial dos dados, evitar redundâncias e oferecer uma interface gráfica amigável, permitindo que usuários realizem operações de CRUD (Create, Read, Update, Delete) de maneira simples e intuitiva.

## Principais Funcionalidades

- **Estrutura Física:** Cadastro e gerenciamento de condomínios, blocos, apartamentos e áreas comuns.
- **Moradores e Veículos:** Gerenciamento de moradores com suporte a múltiplos telefones (atributo multivalorado), cálculo dinâmico de idade (atributo derivado), armazenamento de fotos diretamente no banco de dados (`BYTEA`) e vínculo de veículos.
- **Operações e Portaria:** Agendamento de áreas comuns com verificação de conflitos de horário e controle de entrada e saída de visitantes.
- **Recursos Avançados de Banco de Dados:**
  - **Geração Automática de Chaves:** Utilização de `SERIAL` nas tabelas `Bloco` e `Area_comum`.
  - **Trigger (`atualiza_ocupacao_area`):** Atualiza automaticamente o status de ocupação da área comum ao inserir ou remover reservas.
  - **Stored Procedure (`registrar_saida_visita`):** Registra o horário de saída do visitante utilizando o relógio do servidor PostgreSQL.
  - **View:** Exibição de Funcionários e Cargos, Folha base por condomínio e Moradores e apartamentos.

## Tecnologias e Dependências

- **SGBD:** PostgreSQL 18
- **Linguagem:** Python 3.12
- **Interface Gráfica:** Streamlit
- **Driver de Conexão:** `psycopg2-binary`
- **Manipulação de Dados e Imagens:** `pandas`, `Pillow` e `python-dotenv`
- **Containerização:** Docker e Docker Compose

## Arquitetura do Projeto

O sistema segue uma arquitetura em camadas, separando a interface visual das regras de persistência SQL.

```text
gestao-condominios/
├── database/
│   ├── 01_create_tables.sql         # Criação do schema, tabelas, PKs, FKs e CHECKs
│   ├── 02_views_procs_triggers.sql  # View, Stored Procedure e Trigger
│   └── 03_populate_data.sql         # Carga inicial com registros de demonstração
├── src/
│   ├── database/
│   │   ├── connection.py            # Gerenciamento da conexão com o PostgreSQL
│   │   ├── repo_estrutura.py        # Persistência: Condomínio, Bloco, Apto e Área Comum
│   │   ├── repo_moradores.py        # Persistência: Morador (BYTEA), Telefone e Veículo
│   │   ├── repo_operacoes.py        # Persistência: Reserva, Visitante e Visita
│   │   ├── repo_rh.py               # Persistência: Funcionário, Cargo, Tem e View
│   │   └── utils/
│   │       └── validacao.py         # Validações de CPF, placas, telefones e imagens
│   ├── pages/                       # Telas do sistema (carregadas no menu lateral)
│   └── app.py                       # Página inicial da aplicação
├── docs/                            # Diagramas (DER, MR e Camada de Persistência)
├── Dockerfile                       # Imagem da aplicação Python/Streamlit
├── docker-compose.yml               # Orquestração dos contêineres (PostgreSQL + App)
├── requirements.txt                 # Dependências Python
└── setup_banco.py                   # Script auxiliar para recriar o banco localmente
```

## Como Executar o Projeto

O projeto oferece duas formas de execução: utilizando Docker (recomendado) ou executando diretamente na máquina com Python e PostgreSQL.

### Pré-requisitos

Antes de executar o projeto, verifique os seguintes requisitos:

- **Python 3.12**, para a execução local.
- **Docker e Docker Compose**, para a execução em contêineres.
- **Docker em execução (running)**, caso escolha a execução com Docker. Apenas ter o Docker instalado não é suficiente: o serviço precisa estar iniciado.
- **PostgreSQL 16** instalado e configurado na máquina, caso escolha a execução local (sem Docker).

> **Importante:** Na execução com Docker, não é necessário instalar o PostgreSQL na máquina, pois o banco de dados é iniciado automaticamente em um contêiner. Já na execução local, é necessário possuir uma instalação funcional do PostgreSQL.

### Opção 1: Execução com Docker (Recomendado)

Essa é a forma mais simples de executar o projeto, pois o Docker Compose realiza a inicialização do banco de dados e da aplicação automaticamente.

1. Clone o repositório e entre na pasta do projeto:

```bash
git clone <https://github.com/henrique505/gestao-condominios/>
cd gestao-condominios
```

2. Verifique se o Docker está instalado e em execução (`running`).

3. Inicialize os contêineres com o seguinte comando:

```bash
docker compose up --build -d
```

Na primeira inicialização, o PostgreSQL executará automaticamente os scripts da pasta `database/`, criando as tabelas, triggers, procedures, views e inserindo os dados iniciais.

4. Acesse a interface gráfica pelo navegador:

```text
http://localhost:8501
```

5. Para encerrar a execução ou reiniciar o banco de dados:

```bash
# Encerra os contêineres, mantendo os dados armazenados
docker compose down

# Encerra os contêineres e remove o volume,
# permitindo recriar o banco de dados do zero
docker compose down -v
```

### Opção 2: Execução Local (Python + PostgreSQL)

Caso prefira executar a aplicação diretamente na máquina, sem utilizar Docker, é necessário possuir o Python 3.12 e o PostgreSQL 16 instalados e configurados.

1. Instale as dependências Python:

```bash
pip install -r requirements.txt
```

2. Crie um arquivo `.env` na raiz do projeto com as credenciais de acesso ao PostgreSQL:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=sua_senha
```

3. Crie e popule o banco de dados executando o script de automação:

```bash
python setup_banco.py
```

4. Inicie a aplicação Streamlit:

```bash
streamlit run src/app.py
```

Após a inicialização, acesse a aplicação pelo navegador:

```text
http://localhost:8501
```

## Integrantes do Grupo

- **Gabriel Alexandre Gomes** — Matrícula: `241038942`
- **Henrique de Almeida Santos** — Matrícula: `241020840`
- **Karolina Caldeira Alves do Nascimento** — Matrícula: `252001190`
- **Marianna de Castro Gilberto Penha Ferreira** — Matrícula: `252001109`

---

**Universidade de Brasília (UnB)**  
Departamento de Ciência da Computação  
Disciplina: CIC0097 — Bancos de Dados 
