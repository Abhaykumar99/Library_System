from tkinter import *
from tkinter import ttk, messagebox
import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE  = os.path.join(BASE_DIR, "library.db")

# ── Colors ─────────────────────────────────────────────────────────────────
BG     = "#1e1e2e"
CARD   = "#2a2a3e"
ACCENT = "#89b4fa"
GREEN  = "#a6e3a1"
RED    = "#f38ba8"
YELLOW = "#f9e2af"
GRAY   = "#585b70"
TEXT   = "#cdd6f4"
FONT   = ("Segoe UI", 11)
FONT_B = ("Segoe UI", 11, "bold")
FONT_H = ("Segoe UI", 16, "bold")


# ── Database Setup ──────────────────────────────────────────────────────────
def init_db():
    # SQLite database aur tables banao — agar pehle se hain toh kuch nahi hoga
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # books table — saari books ki details yahan store hongi
    c.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            title     TEXT NOT NULL,
            author    TEXT NOT NULL,
            genre     TEXT,
            year      INTEGER,
            available INTEGER DEFAULT 1
        )
    """)

    # borrow_log table — kaun sa book kab kisko diya/wapas aya
    c.execute("""
        CREATE TABLE IF NOT EXISTS borrow_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id     INTEGER,
            borrower    TEXT NOT NULL,
            borrow_date TEXT,
            return_date TEXT,
            FOREIGN KEY(book_id) REFERENCES books(id)
        )
    """)
    conn.commit()
    conn.close()


def get_conn():
    # har baar naya connection return karo
    return sqlite3.connect(DB_FILE)


# ── CRUD Functions ──────────────────────────────────────────────────────────
def add_book(title, author, genre, year):
    conn = get_conn()
    conn.execute("INSERT INTO books (title, author, genre, year) VALUES (?,?,?,?)",
                 (title, author, genre, year))
    conn.commit()
    conn.close()


def delete_book(book_id):
    conn = get_conn()
    conn.execute("DELETE FROM books WHERE id=?", (book_id,))
    conn.commit()
    conn.close()


def borrow_book(book_id, borrower):
    # book ko unavailable mark karo aur log mein entry daalo
    conn = get_conn()
    conn.execute("UPDATE books SET available=0 WHERE id=?", (book_id,))
    conn.execute("INSERT INTO borrow_log (book_id, borrower, borrow_date) VALUES (?,?,?)",
                 (book_id, borrower, datetime.now().strftime("%d-%m-%Y")))
    conn.commit()
    conn.close()


def return_book(book_id):
    # book wapas ayi — available karo aur return date update karo
    conn = get_conn()
    conn.execute("UPDATE books SET available=1 WHERE id=?", (book_id,))
    conn.execute("""
        UPDATE borrow_log SET return_date=?
        WHERE book_id=? AND return_date IS NULL
    """, (datetime.now().strftime("%d-%m-%Y"), book_id))
    conn.commit()
    conn.close()


def search_books(query=""):
    conn = get_conn()
    q = f"%{query}%"
    rows = conn.execute("""
        SELECT id, title, author, genre, year, available
        FROM books
        WHERE title LIKE ? OR author LIKE ? OR genre LIKE ?
        ORDER BY id DESC
    """, (q, q, q)).fetchall()
    conn.close()
    return rows


def get_borrow_log():
    conn = get_conn()
    rows = conn.execute("""
        SELECT bl.id, b.title, bl.borrower, bl.borrow_date, 
               COALESCE(bl.return_date, 'Not Returned')
        FROM borrow_log bl
        JOIN books b ON bl.book_id = b.id
        ORDER BY bl.id DESC
    """).fetchall()
    conn.close()
    return rows


def get_stats():
    conn = get_conn()
    total    = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    available= conn.execute("SELECT COUNT(*) FROM books WHERE available=1").fetchone()[0]
    borrowed = total - available
    conn.close()
    return total, available, borrowed


# ── UI Refresh ───────────────────────────────────────────────────────────────
def refresh_books(query=""):
    for row in book_tree.get_children():
        book_tree.delete(row)

    for r in search_books(query):
        status = "✅ Available" if r[5] else "📤 Borrowed"
        color  = "avail" if r[5] else "borrow"
        book_tree.insert("", "end", iid=str(r[0]),
                         values=(r[0], r[1], r[2], r[3], r[4], status),
                         tags=(color,))

    total, avail, borrow = get_stats()
    stats_label.config(
        text=f"Total: {total}   Available: {avail}   Borrowed: {borrow}")


def refresh_log():
    for row in log_tree.get_children():
        log_tree.delete(row)
    for r in get_borrow_log():
        log_tree.insert("", "end", values=r)


# ── Dialog: Add Book ─────────────────────────────────────────────────────────
def open_add_dialog():
    dlg = Toplevel(window)
    dlg.title("Add New Book")
    dlg.config(bg=CARD, padx=20, pady=20)
    dlg.resizable(False, False)

    fields = [("Title", ""), ("Author", ""), ("Genre", "Fiction"), ("Year", str(datetime.now().year))]
    entries = {}

    for i, (lbl, default) in enumerate(fields):
        Label(dlg, text=lbl + ":", bg=CARD, fg=TEXT, font=FONT).grid(row=i, column=0, sticky="w", pady=4)
        e = Entry(dlg, bg=BG, fg=TEXT, insertbackground=TEXT, font=FONT, width=30)
        e.insert(0, default)
        e.grid(row=i, column=1, pady=4, padx=(10, 0))
        entries[lbl] = e

    def submit():
        title  = entries["Title"].get().strip()
        author = entries["Author"].get().strip()
        genre  = entries["Genre"].get().strip()
        try:
            year = int(entries["Year"].get().strip())
        except ValueError:
            messagebox.showwarning("Error", "Year number mein daalo!", parent=dlg)
            return
        if not title or not author:
            messagebox.showwarning("Error", "Title aur Author zaroori hain!", parent=dlg)
            return
        add_book(title, author, genre, year)
        refresh_books()
        dlg.destroy()

    Button(dlg, text="Add Book ➕", bg=ACCENT, fg=BG, font=FONT_B,
           relief="flat", padx=12, pady=6, command=submit).grid(
        row=len(fields), column=0, columnspan=2, pady=(12, 0), sticky="ew")


# ── Borrow / Return ──────────────────────────────────────────────────────────
def borrow_selected():
    sel = book_tree.selection()
    if not sel:
        messagebox.showinfo("Select", "Pehle ek book select karo!", parent=window)
        return
    book_id = int(sel[0])
    vals = book_tree.item(sel[0])["values"]

    # already borrowed hai toh nahi ho sakta
    if "Borrowed" in str(vals[5]):
        messagebox.showwarning("Unavailable", "Yeh book abhi available nahi hai!", parent=window)
        return

    dlg = Toplevel(window)
    dlg.title("Borrow Book")
    dlg.config(bg=CARD, padx=20, pady=20)
    dlg.resizable(False, False)

    Label(dlg, text=f"Book: {vals[1]}", bg=CARD, fg=YELLOW, font=FONT_B).pack(pady=(0, 10))
    Label(dlg, text="Borrower ka naam:", bg=CARD, fg=TEXT, font=FONT).pack()
    name_var = Entry(dlg, bg=BG, fg=TEXT, insertbackground=TEXT, font=FONT, width=25)
    name_var.pack(pady=5)
    name_var.focus()

    def confirm():
        name = name_var.get().strip()
        if not name:
            messagebox.showwarning("Error", "Naam daal bhai!", parent=dlg)
            return
        borrow_book(book_id, name)
        refresh_books()
        refresh_log()
        dlg.destroy()

    Button(dlg, text="Confirm Borrow", bg=YELLOW, fg=BG, font=FONT_B,
           relief="flat", padx=10, pady=6, command=confirm).pack(pady=10)


def return_selected():
    sel = book_tree.selection()
    if not sel:
        messagebox.showinfo("Select", "Pehle ek book select karo!", parent=window)
        return
    book_id = int(sel[0])
    vals = book_tree.item(sel[0])["values"]

    if "Available" in str(vals[5]):
        messagebox.showwarning("Already", "Yeh book pehle se available hai!", parent=window)
        return
    return_book(book_id)
    refresh_books()
    refresh_log()


def delete_selected():
    sel = book_tree.selection()
    if not sel:
        return
    book_id = int(sel[0])
    vals = book_tree.item(sel[0])["values"]
    if messagebox.askyesno("Delete", f"Delete '{vals[1]}'?", parent=window):
        delete_book(book_id)
        refresh_books()
        refresh_log()


# ── Main Window ───────────────────────────────────────────────────────────────
window = Tk()
window.title("Day 34 – Library Management System")
window.config(bg=BG, padx=20, pady=20)
window.resizable(True, True)

Label(window, text="📚  Library Management System", bg=BG, fg=ACCENT,
      font=FONT_H).grid(row=0, column=0, columnspan=4, pady=(0, 15))

# ── Search Bar ────────────────────────────────────────────────────────────────
search_var = StringVar()
search_var.trace("w", lambda *a: refresh_books(search_var.get()))  # type karte hi search ho

Label(window, text="🔍 Search:", bg=BG, fg=TEXT, font=FONT).grid(row=1, column=0, sticky="w")
Entry(window, textvariable=search_var, bg=CARD, fg=TEXT,
      insertbackground=TEXT, font=FONT, width=35, relief="flat").grid(
    row=1, column=1, sticky="w", padx=(5, 20), ipady=5)

# ── Action Buttons ────────────────────────────────────────────────────────────
Button(window, text="➕ Add Book", bg=ACCENT, fg=BG, font=FONT_B,
       relief="flat", padx=8, pady=4, command=open_add_dialog).grid(row=1, column=2, padx=4)
Button(window, text="📤 Borrow", bg=YELLOW, fg=BG, font=FONT_B,
       relief="flat", padx=8, pady=4, command=borrow_selected).grid(row=1, column=3, padx=4)
Button(window, text="📥 Return", bg=GREEN, fg=BG, font=FONT_B,
       relief="flat", padx=8, pady=4, command=return_selected).grid(row=1, column=4, padx=4)
Button(window, text="🗑️ Delete", bg=RED, fg=BG, font=FONT_B,
       relief="flat", padx=8, pady=4, command=delete_selected).grid(row=1, column=5, padx=4)

# ── Books Table ────────────────────────────────────────────────────────────────
book_cols = ("ID", "Title", "Author", "Genre", "Year", "Status")
book_tree = ttk.Treeview(window, columns=book_cols, show="headings", height=10)

col_widths = [40, 220, 150, 100, 60, 120]
for col, w in zip(book_cols, col_widths):
    book_tree.heading(col, text=col)
    book_tree.column(col, width=w, anchor="center")

book_tree.grid(row=2, column=0, columnspan=6, pady=12, sticky="ew")

# status ke hisaab se row color
style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background=BG, foreground=TEXT,
                fieldbackground=BG, rowheight=26, font=FONT)
style.configure("Treeview.Heading", background=CARD, foreground=ACCENT, font=FONT_B)
book_tree.tag_configure("avail",  foreground=GREEN)
book_tree.tag_configure("borrow", foreground=YELLOW)

# Stats bar
stats_label = Label(window, text="", bg=BG, fg=GRAY, font=("Segoe UI", 10))
stats_label.grid(row=3, column=0, columnspan=6, sticky="w")

# ── Borrow Log ────────────────────────────────────────────────────────────────
Label(window, text="📋  Borrow History", bg=BG, fg=ACCENT,
      font=FONT_B).grid(row=4, column=0, columnspan=6, sticky="w", pady=(15, 5))

log_cols = ("Log ID", "Book", "Borrower", "Borrowed On", "Returned On")
log_tree = ttk.Treeview(window, columns=log_cols, show="headings", height=6)

log_widths = [60, 220, 150, 110, 110]
for col, w in zip(log_cols, log_widths):
    log_tree.heading(col, text=col)
    log_tree.column(col, width=w, anchor="center")

log_tree.grid(row=5, column=0, columnspan=6, sticky="ew")

# ── Load Data ─────────────────────────────────────────────────────────────────
init_db()     # database aur tables banao agar nahi hain
refresh_books()
refresh_log()
window.mainloop()
