import csv
import sqlite3
from pathlib import Path

# usamos só stdlib; para o seletor de arquivo:
import tkinter as tk
from tkinter import filedialog, messagebox

# ----------------- utilidades -----------------
def normalize_identifier(name: str) -> str:
    import re
    safe = re.sub(r"\W+", "_", name.strip())
    if not safe:
        safe = "col"
    if not re.match(r"^[A-Za-z_]", safe):
        safe = "_" + safe
    return safe.lower()

def detect_delimiter(sample: str, fallback: str = ",") -> str:
    try:
        dialect = csv.Sniffer().sniff(sample)
        return dialect.delimiter
    except Exception:
        return fallback

def read_header_and_iter(csv_path: Path, delimiter: str | None, encoding: str, no_header: bool):
    """
    Reabre o arquivo dentro do gerador para evitar 'I/O operation on closed file'.
    Detecta delimitador e cabeçalho.
    """
    # detectar delimitador
    with open(csv_path, "r", encoding=encoding, newline="") as f:
        sample = f.read(4096)
    delim = delimiter or detect_delimiter(sample, ",")

    # ler primeira linha para decidir headers
    with open(csv_path, "r", encoding=encoding, newline="") as f:
        reader = csv.reader(f, delimiter=delim)
        first = next(reader, None)
        if first is None:
            return [], iter([])

    if no_header:
        headers = [f"c{i+1}" for i in range(len(first))]
        def it():
            with open(csv_path, "r", encoding=encoding, newline="") as f2:
                r2 = csv.reader(f2, delimiter=delim)
                for row in r2:  # não pula nada
                    yield row
        return headers, it()
    else:
        headers = [normalize_identifier(h) for h in first]
        def it():
            with open(csv_path, "r", encoding=encoding, newline="") as f2:
                r2 = csv.reader(f2, delimiter=delim)
                _ = next(r2, None)  # pula header
                for row in r2:
                    yield row
        return headers, it()

def ensure_table(conn: sqlite3.Connection, table: str, headers: list[str], pk: str | None, replace: bool):
    cur = conn.cursor()
    if replace:
        cur.execute(f'DROP TABLE IF EXISTS "{table}";')
    cols = ", ".join([f'"{h}" TEXT' for h in headers])  # compatível com qualquer CSV
    pk_clause = f', PRIMARY KEY("{pk}")' if pk else ""
    ddl = f'CREATE TABLE IF NOT EXISTS "{table}" ({cols}{pk_clause});'
    cur.execute(ddl)
    conn.commit()

def create_indexes(conn: sqlite3.Connection, table: str, indexes: list[str]):
    if not indexes:
        return
    cur = conn.cursor()
    for col in indexes:
        idx = f'idx_{table}_{col}'
        cur.execute(f'CREATE INDEX IF NOT EXISTS "{idx}" ON "{table}"("{col}");')
    conn.commit()

def insert_rows(conn: sqlite3.Connection, table: str, headers: list[str], rows_iter, batch_size: int, null_tokens: set[str]):
    placeholders = ",".join(["?"] * len(headers))
    cols = ",".join([f'"{h}"' for h in headers])
    sql = f'INSERT INTO "{table}" ({cols}) VALUES ({placeholders});'
    cur = conn.cursor()
    batch = []
    total = 0
    for row in rows_iter:
        if not row:
            continue
        vals = [(None if (c is None or str(c).strip() in null_tokens or str(c).strip() == "") else str(c).strip()) for c in row]
        # garantir nº de colunas
        if len(vals) < len(headers):
            vals += [None] * (len(headers) - len(vals))
        elif len(vals) > len(headers):
            vals = vals[:len(headers)]
        batch.append(vals)
        if len(batch) >= batch_size:
            cur.executemany(sql, batch)
            conn.commit()
            total += len(batch)
            batch = []
    if batch:
        cur.executemany(sql, batch)
        conn.commit()
        total += len(batch)
    return total

def run_one_file(db_path: Path, csv_path: Path, table: str | None, append: bool,
                 delimiter: str | None, encoding: str, no_header: bool,
                 pk: str | None, indexes: list[str], batch_size: int, null_tokens: set[str]):
    table_name = normalize_identifier(table or csv_path.stem)
    headers, it = read_header_and_iter(csv_path, delimiter, encoding, no_header)
    if not headers:
        print(f"[vazio] {csv_path.name} não possui linhas; ignorado.")
        return
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        ensure_table(conn, table_name, headers, pk=pk, replace=(not append))
        create_indexes(conn, table_name, indexes)
        total = insert_rows(conn, table_name, headers, it, batch_size=batch_size, null_tokens=null_tokens)
    print(f"[ok] {csv_path.name} → {db_path.name} | tabela {table_name} ({total} linhas).")

# ----------------- modo "run" com seletor de arquivo -----------------
def pick_csv_file() -> Path | None:
    root = tk.Tk()
    root.withdraw()  # oculta janela principal
    root.update()
    path = filedialog.askopenfilename(
        title="Selecione um arquivo CSV",
        filetypes=[("CSV files", "*.csv"), ("Todos os arquivos", "*.*")]
    )
    root.destroy()
    return Path(path) if path else None

def main_run():
    # 1) escolher o CSV
    csv_path = pick_csv_file()
    if not csv_path:
        print("Nenhum arquivo selecionado.")
        return

    # encoding padrão: tenta utf-8-sig para lidar com BOM; se falhar, tenta latin-1
    encodings_to_try = ["utf-8-sig", "utf-8", "latin-1"]
    chosen_encoding = None
    for enc in encodings_to_try:
        try:
            with open(csv_path, "r", encoding=enc) as _f:
                _f.read(1024)
            chosen_encoding = enc
            break
        except Exception:
            continue
    if not chosen_encoding:
        messagebox.showerror("Erro", "Não foi possível ler o CSV com encodings comuns (utf-8/latin-1).")
        return

    # 2) definir caminho do DB: <csv_stem>_sql.db na MESMA pasta do CSV
    db_path = csv_path.with_name(f"{csv_path.stem}_sql.db")

    # 3) nome da tabela = nome do arquivo
    table_name = csv_path.stem

    # 4) executar import (assumimos que o CSV tem header; mude no_header=True se precisar)
    try:
        run_one_file(
            db_path=db_path,
            csv_path=csv_path,
            table=table_name,
            append=False,            # sempre recria a tabela ao rodar
            delimiter=None,          # auto (Sniffer)
            encoding=chosen_encoding,
            no_header=False,         # altere para True se seus CSVs não tiverem cabeçalho
            pk=None,                 # sem PK fixa (pode ajustar aqui se tiver uma coluna id)
            indexes=[],              # adicione colunas aqui, ex.: ["data"]
            batch_size=1000,
            null_tokens={"", "NA", "null", "NULL"},
        )
        messagebox.showinfo("Concluído",
                            f"Importado:\nCSV: {csv_path.name}\nDB: {db_path.name}\nTabela: {normalize_identifier(table_name)}")
    except Exception as e:
        messagebox.showerror("Erro ao importar", str(e))
        raise

if __name__ == "__main__":
    # Executa em modo "run": abre uma janela para escolher o CSV e cria <csv>_sql.db
    main_run()