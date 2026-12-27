import json
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk

from config import MAX_LOANS
from models import Book

DATA = Path(__file__).with_name("books.json")
COLUMNS = ("Атауы", "Авторы", "Жылы", "Күйі", "Ескі ме")


class Library(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Кітапхана жүйесі")
        self.geometry("860x520")
        self.books = []
        self.loaned = set()
        self.load()

        form = ttk.LabelFrame(self, text="Кітап карточкасы", padding=8)
        form.pack(fill="x", padx=10, pady=8)
        self.entries = []
        for i, name in enumerate(COLUMNS[:3]):
            ttk.Label(form, text=name).grid(row=0, column=i * 2, padx=4)
            entry = ttk.Entry(form, width=24 if i < 2 else 8)
            entry.grid(row=0, column=i * 2 + 1, padx=4)
            self.entries.append(entry)

        bar = ttk.Frame(self, padding=(10, 0))
        bar.pack(fill="x")
        for text, command in (("Қосу", self.add), ("Өзгерту", self.edit), ("Жою", self.delete),
                              ("Беру", self.lend), ("Қайтару", self.give_back)):
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=3)

        search = ttk.Frame(self, padding=(10, 8))
        search.pack(fill="x")
        ttk.Label(search, text="Іздеу:").pack(side="left")
        self.query = tk.StringVar()
        self.old_only = tk.BooleanVar()
        ttk.Entry(search, textvariable=self.query, width=32).pack(side="left", padx=6)
        ttk.Checkbutton(search, text="Тек ескі кітаптар (20 жылдан асқан)",
                        variable=self.old_only, command=self.refresh).pack(side="left")
        self.query.trace_add("write", lambda *_: self.refresh())

        self.table = ttk.Treeview(self, columns=COLUMNS, show="headings", selectmode="browse")
        for name, width in zip(COLUMNS, (260, 220, 80, 110, 90)):
            self.table.heading(name, text=name, command=lambda n=name: self.sort_by(n))
            self.table.column(name, width=width)
        self.table.pack(fill="both", expand=True, padx=10)
        self.table.bind("<<TreeviewSelect>>", self.fill)

        self.status = ttk.Label(self, padding=10)
        self.status.pack(fill="x")
        self.sort_column = "Атауы"
        self.refresh()

    def load(self):
        if DATA.exists():
            for item in json.loads(DATA.read_text(encoding="utf-8")):
                book = Book(item["title"], item["author"], item["year"])
                self.books.append(book)
                if item["loaned"]:
                    self.loaned.add(book)

    def save(self):
        items = [{"title": b.title, "author": b.author, "year": b.year,
                  "loaned": b in self.loaned} for b in self.books]
        DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    def read_book(self):
        title, author, year = (e.get().strip() for e in self.entries)
        if not title or not author or not year.isdecimal() or not 0 < int(year) <= date.today().year:
            messagebox.showwarning("Қате", "Атауы, авторы және жылын дұрыс толтырыңыз")
            return None
        return Book(title, author, int(year))

    def selected(self):
        choice = self.table.selection()
        if not choice:
            messagebox.showinfo("Ескерту", "Алдымен кестеден кітап таңдаңыз")
            return None
        return self.books[int(choice[0])]

    def changed(self):
        self.save()
        self.refresh()

    def add(self):
        book = self.read_book()
        if book:
            self.books.append(book)
            for entry in self.entries:
                entry.delete(0, "end")
            self.changed()

    def edit(self):
        old = self.selected()
        new = old and self.read_book()
        if new:
            self.books[self.books.index(old)] = new
            if old in self.loaned:
                self.loaned.remove(old)
                self.loaned.add(new)
            self.changed()

    def delete(self):
        book = self.selected()
        if book and messagebox.askyesno("Жою", f"{book.title} жойылсын ба?"):
            self.books.remove(book)
            self.loaned.discard(book)
            self.changed()

    def lend(self):
        book = self.selected()
        if not book:
            return
        if book in self.loaned:
            messagebox.showinfo("Ескерту", "Бұл кітап берілген")
        elif len(self.loaned) >= MAX_LOANS:
            messagebox.showwarning("Шектеу", f"Ең көбі {MAX_LOANS} кітап беруге болады")
        else:
            self.loaned.add(book)
            self.changed()

    def give_back(self):
        book = self.selected()
        if book:
            self.loaned.discard(book)
            self.changed()

    def fill(self, _event):
        if self.table.selection():
            book = self.books[int(self.table.selection()[0])]
            for entry, value in zip(self.entries, (book.title, book.author, book.year)):
                entry.delete(0, "end")
                entry.insert(0, value)

    def sort_by(self, column):
        self.sort_column = column
        self.refresh()

    def row(self, book):
        return (book.title, book.author, book.year,
                "Берілген" if book in self.loaned else "Қорда",
                "Иә" if book.is_old() else "Жоқ")

    def refresh(self):
        kept = self.table.selection()
        chosen = self.books[int(kept[0])] if kept and int(kept[0]) < len(self.books) else None
        self.table.delete(*self.table.get_children())
        text = self.query.get().lower()
        column = COLUMNS.index(self.sort_column)
        for i, book in sorted(enumerate(self.books), key=lambda p: str(self.row(p[1])[column]).lower()):
            if text in f"{book.title} {book.author}".lower() and (not self.old_only.get() or book.is_old()):
                self.table.insert("", "end", iid=str(i), values=self.row(book))
                if book is chosen:
                    self.table.selection_set(str(i))
        self.status.config(text=f"Кітап саны: {len(self.books)}    Берілген: {len(self.loaned)} / {MAX_LOANS}")


if __name__ == "__main__":
    Library().mainloop()
