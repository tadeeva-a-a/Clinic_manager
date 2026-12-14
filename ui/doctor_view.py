"""Управление врачами (CRUD)."""
import tkinter as tk
from tkinter import ttk, messagebox
import logging

from database.db import Database
from services.clinic_registry import ClinicRegistry
from Exceptions import ClinicException, validate_doctor_data
from ui.utils import make_button, show_error_dialog

logger = logging.getLogger(__name__)


class DoctorMixin:
    """Миксин с методами для работы с врачами."""

    def show_doctors_manager(self):
        win = tk.Toplevel(self)
        win.title("Врачи — управление")
        win.geometry("900x480")
        win.transient(self)
        win.configure(bg="#F3F6FA")

        columns = ("id", "full_name", "birth_date", "specialization")
        tree = ttk.Treeview(win, columns=columns, show="headings")
        for col, title, w in [
            ("id", "ID", 60),
            ("full_name", "ФИО", 300),
            ("birth_date", "Дата рождения", 140),
            ("specialization", "Специализация", 220),
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=w, anchor="w")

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
                for d in reg.doctors.get_all():
                    bdate = d.birth_date.strftime("%d.%m.%Y") if hasattr(d.birth_date, 'strftime') else str(d.birth_date)
                    tree.insert("", "end", values=(
                        d.person_id,
                        d.full_name,
                        bdate,
                        d.specialization,
                    ))
            except Exception as e:
                show_error_dialog(win, e)
            finally:
                db.close()

        def add():
            self.doctor_form("Добавить врача", on_saved=refresh)

        def edit():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Врачи", "Выберите врача.", parent=win)
                return
            values = tree.item(sel[0], "values")
            db = Database()
            try:
                doctor = ClinicRegistry(db).doctors.get_by_id(int(values[0]))
            except Exception as e:
                show_error_dialog(win, e)
                return
            finally:
                db.close()
            if doctor:
                self.doctor_form("Редактировать врача", doctor=doctor, on_saved=refresh)

        def delete():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Врачи", "Выберите врача.", parent=win)
                return
            values = tree.item(sel[0], "values")
            if not messagebox.askyesno("Удаление", f"Удалить врача {values[1]}?", parent=win):
                return
            db = Database()
            try:
                reg = ClinicRegistry(db)
                reg.remove_doctor(int(values[0]))
                db.commit()
            except Exception as e:
                db.rollback()
                show_error_dialog(win, e)
            finally:
                db.close()
            refresh()

        bar = tk.Frame(win, bg="#F3F6FA")
        bar.pack(fill="x", side="bottom", pady=6)
        make_button(bar, "Добавить", add).pack(side="left", padx=4)
        make_button(bar, "Изменить", edit).pack(side="left", padx=4)
        make_button(bar, "Удалить", delete).pack(side="left", padx=4)
        make_button(bar, "Обновить", refresh).pack(side="left", padx=4)

        refresh()

    def doctor_form(self, title, doctor=None, on_saved=None):
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry("480x260")
        win.transient(self)
        win.grab_set()
        win.configure(bg="#F3F6FA")

        tk.Label(win, text=title, font=("Arial", 14, "bold"), bg="#F3F6FA", fg="#243B64").pack(pady=(16, 10))

        form = tk.Frame(win, bg="#F3F6FA")
        form.pack(fill="x", padx=20)

        tk.Label(form, text="ФИО:", bg="#F3F6FA").grid(row=0, column=0, sticky="w", pady=6)
        name_entry = ttk.Entry(form, width=40)
        name_entry.grid(row=0, column=1, pady=6)

        tk.Label(form, text="Дата рождения (ДД.ММ.ГГГГ):", bg="#F3F6FA").grid(row=1, column=0, sticky="w", pady=6)
        birth_entry = ttk.Entry(form, width=40)
        birth_entry.grid(row=1, column=1, pady=6)

        tk.Label(form, text="Специализация:", bg="#F3F6FA").grid(row=2, column=0, sticky="w", pady=6)
        spec_entry = ttk.Entry(form, width=40)
        spec_entry.grid(row=2, column=1, pady=6)

        if doctor is not None:
            name_entry.insert(0, doctor.full_name)
            bdate = doctor.birth_date.strftime("%d.%m.%Y") if hasattr(doctor.birth_date, 'strftime') else str(doctor.birth_date)
            birth_entry.insert(0, bdate)
            spec_entry.insert(0, doctor.specialization)

        def save():
            try:
                data = validate_doctor_data(
                    name_entry.get(),
                    birth_entry.get(),
                    spec_entry.get(),
                )
                db = Database()
                try:
                    reg = ClinicRegistry(db)
                    if doctor is None:
                        from models.doctor import Doctor
                        reg.add_doctor(Doctor(
                            person_id=0,
                            full_name=data["full_name"],
                            birth_date=data["birth_date"],
                            specialization=data["specialization"],
                        ))
                    else:
                        doctor.full_name = data["full_name"]
                        doctor.birth_date = data["birth_date"]
                        doctor.specialization = data["specialization"]
                        reg.update_doctor(doctor)
                    db.commit()
                finally:
                    db.close()
                win.destroy()
                if on_saved:
                    on_saved()
            except ClinicException as e:
                show_error_dialog(win, e)
            except Exception as e:
                logger.exception("Ошибка сохранения врача")
                show_error_dialog(win, e, title="Ошибка базы данных")

        make_button(win, "Сохранить", save).pack(pady=14)