# CSV → SQLite Converter

Projeto simples em **Python** para converter arquivos CSV em bases SQLite e consultar rapidamente o resultado.  
Funciona 100% local, sem dependências externas e sem necessidade de terminal — basta rodar os scripts no **Run (F5)** do VSCode.

## 🚀 Como usar

### 1. Converter CSV em SQLite
- Execute **`app.py`** (Run ▶ no VSCode ou `python app.py`).
- Vai abrir uma janelinha → escolha o arquivo CSV.
- Será criado automaticamente um banco no mesmo diretório, com o nome:

```
<nome_do_csv>_sql.db
```

- A tabela criada terá o nome do arquivo CSV (normalizado, ex.: `dados.csv` → tabela `dados`).

### 2. Conferir o banco gerado
- Execute **`check.py`**.
- Vai abrir uma janelinha → escolha o arquivo `.db`.
- O script mostra no console:
  - Nome do banco
  - Tabelas encontradas
  - Colunas da tabela
  - Quantidade total de linhas
  - Primeiras 10 linhas de dados

## 📂 Estrutura de Arquivos

```
csv2sqlite/
├─ app.py        # Script principal para conversão CSV → SQLite
├─ check.py      # Script auxiliar para visualizar tabelas/dados do .db
├─ dados.csv     # (exemplo de arquivo CSV)
└─ dados_sql.db  # (gerado automaticamente a partir do CSV)
```

## 🛠️ Requisitos

- Python 3.10+ instalado  
- Nenhuma dependência externa (usa apenas **bibliotecas padrão** do Python)

## 💡 Observações Importantes

- O programa detecta automaticamente o delimitador do CSV (vírgula, ponto e vírgula etc).  
- Assume que o CSV tem **cabeçalho**.  
  - Se precisar rodar sem cabeçalho, edite no `app.py`:  
    ```python
    no_header=False  # mude para True
    ```
- Colunas são importadas como **TEXT** (SQLite converte automaticamente para número/data quando possível).  
- Valores vazios, `"NA"`, `"null"`, `"NULL"` são tratados como **NULL** no banco.  