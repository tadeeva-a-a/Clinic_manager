"""Управление расписанием (CRUD)."""
import tkinter as tk
from tkinter import ttk, messagebox
import logging
from datetime import datetime

from database.db import Database
from services.clinic_registry import ClinicRegistry
from Exceptions import ClinicException, validate_schedule_data, ValidationException
from ui.utils import make_button, show_error_dialog

logger = logging.getLogger(__name__)


class ScheduleMixin:
    """Миксин с методами для работы с расписанием."""

    def show_schedules_manager(self):
        win = tk.Toplevel(self)
        win.title("Расписание врачей — управление")
        win.geometry("1000x500")
        win.transient(self)
        win.configure(bg="#F3F6FA")

        top = tk.Frame(win, bg="#F3F6FA")
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="Врач:", bg="#F3F6FA").pack(side="left", padx=(0, 6))

        db0 = Database()
        try:
            doctors = ClinicRegistry(db0).doctors.get_all()
        except Exception as e:
            show_error_dialog(win, e)
            return
        finally:
            db0.close()

        doctor_map = {
            f"{d.full_name} — {d.specialization} (ID {d.person_id})": d.person_id
            for d in doctors
        }
        combo = ttk.Combobox(top, values=list(doctor_map.keys()), state="readonly", width=60)
        combo.pack(side="left")
        if doctor_map:
            combo.current(0)

        columns = ("room", "day", "start", "end")
        tree = ttk.Treeview(win, columns=columns, show="headings")
        for col, title, w in [
            ("room", "Кабинет", 100),
            ("day", "День недели", 180),
            ("start", "Начало", 100),
            ("end", "Конец", 100),
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=w, anchor="center")
        tree.pack(fill="both", expand=True, padx=12, pady=6)

        def current_doctor_id():
            return doctor_map.get(combo.get())

        def refresh(*_):
            for item in tree.get_children():
                tree.delete(item)
            doc_id = current_doctor_id()
            if not doc_id:
                return
            db = Database()
            try:
                reg = ClinicRegistry(db)
                for s in reg.schedules.get_by_doctor(doc_id):
                    st = s.start_time.strftime("%H:%M") if hasattr(s.start_time, 'strftime') else str(s.start_time)
                    et = s.end_time.strftime("%H:%M") if hasattr(s.end_time, 'strftime') else str(s.end_time)
                    tree.insert("", "end", values=(
                        s.room_number,
                        s.day_of_week,
                        st,
                        et,
                    ))
            except Exception as e:
                show_error_dialog(win, e)
            finally:
                db.close()

        combo.bind("<<ComboboxSelected>>", refresh)

        def add():
            doc_id = current_doctor_id()
            if not doc_id:
                messagebox.showwarning("Расписание", "Выберите врача.", parent=win)
                return
            self.schedule_form("Добавить запись расписания", doc_id, on_saved=refresh)

        def edit():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Расписание", "Выберите запись для редактирования.", parent=win)
                return
            values = tree.item(sel[0], "values")
            self.schedule_form(
                "Редактировать расписание",
                current_doctor_id(),
                schedule_data=values,
                on_saved=refresh
            )

        def delete():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Расписание", "Выберите запись.", parent=win)
                return
            doc_id = current_doctor_id()
            values = tree.item(sel[0], "values")
            if not messagebox.askyesno(
                "Удаление",
                f"Удалить запись: {values[1]} {values[2]}-{values[3]}?",
                parent=win,
            ):
                return
            db = Database()
            try:
                with db.cursor() as cur:
                    cur.execute(
                        """
                        DELETE FROM schedules
                        WHERE doctor_id=%s AND day_of_week=%s
                          AND start_time=%s AND end_time=%s
                        """,
                        (doc_id, values[1], values[2], values[3]),
                    )
                db.commit()
            except Exception as e:
                db.rollback()
                show_error_dialog(win, e)
            finally:
                db.close()
            refresh()

        bar = tk.Frame(win, bg="#F3F6FA")
        bar.pack(fill="x", pady=6)
        make_button(bar, "Добавить", add).pack(side="left", padx=4)
        make_button(bar, "Изменить", edit).pack(side="left", padx=4)
        make_button(bar, "Удалить", delete).pack(side="left", padx=4)
        make_button(bar, "Обновить", refresh).pack(side="left", padx=4)

        refresh()

    def schedule_form(self, title, doctor_id, schedule_data=None, on_saved=None):
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry("480x300")
        win.transient(self)
        win.grab_set()
        win.configure(bg="#F3F6FA")

        tk.Label(win, text=title, font=("Arial", 14, "bold"), bg="#F3F6FA", fg="#243B64").pack(pady=(16, 10))

        form = tk.Frame(win, bg="#F3F6FA")
        form.pack(fill="x", padx=20)

        tk.Label(form, text="Кабинет:", bg="#F3F6FA").grid(row=0, column=0, sticky="w", pady=6)
        room_entry = ttk.Entry(form, width=30)
        room_entry.grid(row=0, column=1, pady=6)

        tk.Label(form, text="День недели:", bg="#F3F6FA").grid(row=1, column=0, sticky="w", pady=6)
        days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        day_combo = ttk.Combobox(form, values=days, state="readonly", width=27)
        day_combo.grid(row=1, column=1, pady=6)
        day_combo.current(0)

        tk.Label(form, text="Начало (ЧЧ:ММ):", bg="#F3F6FA").grid(row=2, column=0, sticky="w", pady=6)
        start_entry = ttk.Entry(form, width=30)
        start_entry.grid(row=2, column=1, pady=6)

        tk.Label(form, text="Конец (ЧЧ:ММ):", bg="#F3F6FA").grid(row=3, column=0, sticky="w", pady=6)
        end_entry = ttk.Entry(form, width=30)
        end_entry.grid(row=3, column=1, pady=6)

        # Заполнение полей, если это редактирование
        if schedule_data:
            room_entry.insert(0, schedule_data[0])
            day_combo.set(schedule_data[1])
            start_entry.insert(0, schedule_data[2])
            end_entry.insert(0, schedule_data[3])

        def save():
            try:
                # 1. Валидация данных (диапазоны кабинетов, время, длина > 1.5ч)
                data = validate_schedule_data(
                    room_entry.get(),
                    day_combo.get(),
                    start_entry.get(),
                    end_entry.get(),
                )

                db = Database()
                try:
                    with db.cursor() as cur:
                        # --- ПРОВЕРКА 1: Не занят ли кабинет другим врачом ---
                        cur.execute("""
                            SELECT start_time, end_time FROM schedules
                            WHERE room_number = %s AND day_of_week = %s
                        """, (data["room_number"], data["day_of_week"]))
                        existing_rooms = cur.fetchall()

                        for row in existing_rooms:
                            ex_start = row["start_time"]
                            ex_end = row["end_time"]

                            # Проверка на пересечение времени
                            if (data["start_time"] < ex_end) and (data["end_time"] > ex_start):
                                # Если это редактирование той же записи — игнорируем
                                if schedule_data and str(ex_start) == str(schedule_data[2]) and str(ex_end) == str(
                                        schedule_data[3]):
                                    continue
                                raise ValidationException(
                                    f"Кабинет {data['room_number']} уже занят другим врачом в это время!")

                        # --- ПРОВЕРКА 2: Не работает ли этот врач в другой комнате в этот день? ---
                        cur.execute("""
                            SELECT room_number, start_time, end_time FROM schedules
                            WHERE doctor_id = %s AND day_of_week = %s
                        """, (doctor_id, data["day_of_week"]))
                        existing_doctor_days = cur.fetchall()

                        for row in existing_doctor_days:
                            ex_room = row["room_number"]
                            ex_start = row["start_time"]
                            ex_end = row["end_time"]

                            # Если это редактирование той же записи — игнорируем
                            if schedule_data and str(ex_start) == str(schedule_data[2]) and str(ex_end) == str(
                                    schedule_data[3]):
                                continue

                            # Если кабинет другой — выдаем ошибку
                            if ex_room != data["room_number"]:
                                raise ValidationException(
                                    f"Врач уже работает в этот день в кабинете {ex_room}. "
                                    f"В один день врач может работать только в одном кабинете."
                                )

                    # --- ЕСЛИ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ, СОХРАНЯЕМ ---
                    # Если это редактирование, удаляем старую запись
                    if schedule_data:
                        with db.cursor() as cur:
                            cur.execute(
                                """
                                DELETE FROM schedules 
                                WHERE doctor_id=%s AND day_of_week=%s 
                                  AND start_time=%s AND end_time=%s
                                """,
                                (doctor_id, schedule_data[1], schedule_data[2], schedule_data[3])
                            )

                    # Добавляем новую
                    from models.schedule import Schedule
                    schedule = Schedule(
                        room_number=data["room_number"],
                        day_of_week=data["day_of_week"],
                        start_time=data["start_time"],
                        end_time=data["end_time"],
                    )
                    reg = ClinicRegistry(db)
                    reg.add_schedule(doctor_id, schedule)
                    db.commit()
                except Exception:
                    db.rollback()
                    raise
                finally:
                    db.close()

                win.destroy()
                if on_saved:
                    on_saved()
            except ClinicException as e:
                show_error_dialog(win, e)
            except Exception as e:
                logger.exception("Ошибка сохранения расписания")
                show_error_dialog(win, e, title="Ошибка базы данных")

        make_button(win, "Сохранить", save).pack(pady=14)