"""Общие утилиты для интерфейса (кнопки, ошибки, таблицы)."""
import tkinter as tk
from tkinter import ttk, messagebox
import traceback
import logging

from Exceptions import (
    ValidationException,
    DatabaseException,
    PatientNotFoundException,
    XMLImportException,
)

logger = logging.getLogger(__name__)


def make_button(parent, text, command, bg="#315B96"):
    """Создаёт стилизованную кнопку."""
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg="white",
        activebackground="#244675",
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        font=("Arial", 9, "bold"),
        padx=12,
        pady=8,
    )


def show_error_dialog(parent, error, title="Ошибка"):
    """Выводит ошибку в консоль (полный стек) и показывает диалог."""
    traceback.print_exc()

    if isinstance(error, ValidationException):
        title = "Ошибка ввода"
    elif isinstance(error, DatabaseException):
        title = "Ошибка базы данных"
    elif isinstance(error, PatientNotFoundException):
        title = "Пациент не найден"
    elif isinstance(error, XMLImportException):
        title = "Ошибка XML"

    messagebox.showerror(title, str(error), parent=parent)


def create_table_window(parent, title, columns, rows):
    """Универсальное окно с таблицей для отчётов."""
    win = tk.Toplevel(parent)
    win.title(title)
    win.geometry("820x420")
    win.transient(parent)
    win.configure(bg="#F3F6FA")

    tree = ttk.Treeview(win, columns=columns, show="headings")
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=130, anchor="w")

    scroll = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
    scroll.pack(side="right", fill="y", padx=(0, 12), pady=12)

    for row in rows:
        tree.insert("", "end", values=row)

    if not rows:
        tk.Label(
            win, text="Нет данных", bg="#F3F6FA", fg="#64748B"
        ).pack(pady=6)
    return win