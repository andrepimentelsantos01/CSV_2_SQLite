import sqlite3
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

def pick_db() -> Path | None:
    root = tk.Tk()
    root.withdraw()
    root.update()
    path = filedialog.askopenfilename(
        title="Selecione o arquivo .db",
        filetypes=[("SQLite DB", "*.db;*.sqlite;*.sqlite3"), ("Todos os arquivos", "*.*")]
    )
    root.destroy()
    return Path(path) if path else None

def main():
    db_path = pick_db()
    if not db_path:
        print("Nenhum .db selecionado.")
        return

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        # Listar tabelas
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = [t[0] for t in cur.fetchall()]
        if not tables:
            messagebox.showinfo("Sem tabelas", f"O banco '{db_path.name}' não possui tabelas.")
            conn.close()
            return

        print(f"Banco: {db_path}")
        print("Tabelas encontradas:", tables)

        # Para cada tabela, mostrar colunas e primeiras 10 linhas
        for tbl in tables:
            print("\n=== Tabela:", tbl, "===")
            cur.execute(f"PRAGMA table_info('{tbl}');")
            cols = [c[1] for c in cur.fetchall()]
            print("Colunas:", cols)

            cur.execute(f"SELECT COUNT(*) FROM '{tbl}';")
            total = cur.fetchone()[0]
            print("Total de linhas:", total)

            cur.execute(f"SELECT * FROM '{tbl}' LIMIT 10;")
            rows = cur.fetchall()
            print("Primeiras 10 linhas:")
            for r in rows:
                print(r)

        conn.close()
        messagebox.showinfo("OK", f"Consulta concluída.\nBanco: {db_path.name}\nTabelas: {len(tables)}")
    except Exception as e:
        messagebox.showerror("Erro", str(e))
        raise

if __name__ == "__main__":
    main()