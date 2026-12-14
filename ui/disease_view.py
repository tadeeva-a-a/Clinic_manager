"""Управление справочником болезней."""
import tkinter as tk
from tkinter import ttk, messagebox
import logging

from database.db import Database
from services.clinic_registry import ClinicRegistry
from ui.utils import make_button, show_error_dialog

logger = logging.getLogger(__name__)


class DiseaseMixin:
    def show_diseases_manager(self):
        """Окно управления справочником болезней."""
        win = tk.Toplevel(self)
        win.title("Справочник болезней")
        win.geometry("500x400")
        win.transient(self)
        win.configure(bg="#F3F6FA")

        columns = ("id", "name")
        tree = ttk.Treeview(win, columns=columns, show="headings")
        tree.heading("id", text="ID")
        tree.heading("name", text="Название болезни")
        tree.column("id", width=50, anchor="center")
        tree.column("name", width=350, anchor="w")

        scroll = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
        scroll.pack(side="right", fill="y", padx=(0, 12), pady=12)

        def refresh():
            for item in tree.get_children():
                tree.delete(item)
            db = Database()
            try:
                reg = ClinicRegistry(db)
                for d in reg.diseases.get_all():
                    tree.insert("", "end", values=(d.disease_id, d.name))
            except Exception as e:
                show_error_dialog(win, e)
            finally:
                db.close()

        def add():
            add_win = tk.Toplevel(win)
            add_win.title("Добавить болезнь")
            add_win.geometry("350x150")
            add_win.transient(win)
            add_win.grab_set()
            add_win.configure(bg="#F3F6FA")

            tk.Label(add_win, text="Название болезни:", bg="#F3F6FA").pack(pady=(15, 5))
            name_entry = ttk.Entry(add_win, width=40)
            name_entry.pack(pady=5)

            def save():
                name = name_entry.get().strip()
                if not name:
                    messagebox.showwarning("Ошибка", "Название не может быть пустым.", parent=add_win)
                    return
                db = Database()
                try:
                    reg = ClinicRegistry(db)
                    reg.add_disease(name)
                    db.commit()
                    add_win.destroy()
                    refresh()
                except Exception as e:
                    db.rollback()
                    show_error_dialog(add_win, e, title="Ошибка базы данных")
                finally:
                    db.close()

            make_button(add_win, "Сохранить", save).pack(pady=15)

        def delete():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Удалить", "Выберите болезнь.", parent=win)
                return
            values = tree.item(sel[0], "values")
            if not messagebox.askyesno("Удаление",
                                       f"Удалить болезнь «{values[1]}»?\n(Внимание: если она используется в записях, удалить не получится)",
                                       parent=win):
                return
            db = Database()
            try:
                with db.cursor() as cur:
                    cur.execute("DELETE FROM diseases WHERE disease_id = %s", (values[0],))
                db.commit()
                refresh()
            except Exception as e:
                db.rollback()
                show_error_dialog(win, e, title="Ошибка удаления (возможно, болезнь используется)")
            finally:
                db.close()

        bar = tk.Frame(win, bg="#F3F6FA")
        bar.pack(fill="x", side="bottom", pady=6)
        make_button(bar, "Добавить", add).pack(side="left", padx=4)
        make_button(bar, "Удалить", delete).pack(side="left", padx=4)
        make_button(bar, "Обновить", refresh).pack(side="left", padx=4)

        refresh()