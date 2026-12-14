"""Запросы администратора."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import logging
from datetime import datetime, date

from database.db import Database
from services.clinic_registry import ClinicRegistry
from services.admin_queries import AdminQueryService
from ui.utils import create_table_window, show_error_dialog, make_button

logger = logging.getLogger(__name__)


class ReportsMixin:
    """Миксин с методами для отчётов и запросов администратора."""

    def show_doctors_report(self):
        db = Database()
        try:
            service = AdminQueryService(ClinicRegistry(db))
            data = service.list_doctors()
        except Exception as e:
            show_error_dialog(self, e)
            return
        finally:
            db.close()
        create_table_window(
            self, "Список врачей и специализаций",
            ("ID", "ФИО", "Специализация"),
            [(d.doctor_id, d.full_name, d.specialization) for d in data],
        )

    def show_schedule_report(self):
        db = Database()
        try:
            service = AdminQueryService(ClinicRegistry(db))
            data = service.list_schedules()
        except Exception as e:
            show_error_dialog(self, e)
            return
        finally:
            db.close()
        create_table_window(
            self, "График работы врачей",
            ("ID врача", "Врач", "Кабинет", "День", "Начало", "Конец"),
            [
                (s.doctor_id, s.doctor_name, s.room_number,
                 s.day_of_week, s.start_time, s.end_time)
                for s in data
            ],
        )

    def show_certificate(self):
        """Запрос №3: справка о болезни пациента с возможностью редактирования."""
        try:
            patient = self.selected_patient()
        except Exception as e:
            show_error_dialog(self, e)
            return

        db = Database()
        try:
            reg = ClinicRegistry(db)
            full_patient = reg.get_patient(int(patient["id"]))
        except Exception as e:
            show_error_dialog(self, e)
            return
        finally:
            db.close()

        if not full_patient or not full_patient.records:
            messagebox.showinfo("Справка", "У пациента нет записей.", parent=self)
            return

        last_record = full_patient.records[-1]

        def build_text():
            db2 = Database()
            try:
                doctor = ClinicRegistry(db2).doctors.get_by_id(last_record.doctor_id)
                doc_name = doctor.full_name if doctor else "неизвестен"
            finally:
                db2.close()
            return last_record.to_certificate(full_patient.full_name, doc_name)

        win = tk.Toplevel(self)
        win.title(f"Справка — {patient['full_name']}")
        win.geometry("650x550")
        win.transient(self)
        win.configure(bg="#F3F6FA")

        text_widget = tk.Text(win, wrap="word", font=("Courier New", 10), padx=10, pady=10)
        text_widget.pack(fill="both", expand=True, padx=12, pady=(12, 0))
        text_widget.insert("1.0", build_text())
        text_widget.config(state="disabled")

        def refresh_text():
            text_widget.config(state="normal")
            text_widget.delete("1.0", tk.END)
            text_widget.insert("1.0", build_text())
            text_widget.config(state="disabled")

        def copy_to_clipboard():
            self.clipboard_clear()
            self.clipboard_append(build_text())
            messagebox.showinfo("Копирование", "Текст справки скопирован.", parent=win)

        def save_to_pdf():
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.platypus import SimpleDocTemplate, Paragraph
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm

            path = filedialog.asksaveasfilename(
                title="Сохранить справку в PDF",
                defaultextension=".pdf",
                filetypes=[("PDF-файлы", "*.pdf")],
                initialfile=f"Справка_{full_patient.full_name.replace(' ', '_')}.pdf",
                parent=win
            )
            if not path:
                return

            try:
                font_name = "Helvetica"
                for font_path in ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
                    try:
                        pdfmetrics.registerFont(TTFont('ClinicFont', font_path))
                        font_name = 'ClinicFont'
                        break
                    except Exception:
                        pass

                doc = SimpleDocTemplate(
                    path, pagesize=A4,
                    rightMargin=20*mm, leftMargin=20*mm,
                    topMargin=20*mm, bottomMargin=20*mm,
                )

                styles = getSampleStyleSheet()
                style_normal = ParagraphStyle(
                    'ClinicNormal', parent=styles['Normal'],
                    fontName=font_name, fontSize=12, leading=16
                )

                text_content = build_text()
                story = []
                for line in text_content.split('\n'):
                    safe_line = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    if safe_line.strip() == "":
                        story.append(Paragraph("<br/>", style_normal))
                    else:
                        story.append(Paragraph(safe_line, style_normal))

                doc.build(story)
                messagebox.showinfo("Успех", "Справка успешно сохранена в PDF!", parent=win)

            except Exception as e:
                logger.exception("Ошибка сохранения в PDF")
                messagebox.showerror("Ошибка", f"Не удалось сохранить в PDF:\n{e}", parent=win)

        def edit_record():
            edit_win = tk.Toplevel(win)
            edit_win.title("Редактирование записи")
            edit_win.geometry("480x380")
            edit_win.transient(win)
            edit_win.grab_set()
            edit_win.configure(bg="#F3F6FA")

            tk.Label(edit_win, text="Диагноз:", bg="#F3F6FA").grid(row=0, column=0, sticky="w", padx=15, pady=10)
            diag_entry = ttk.Entry(edit_win, width=40)
            diag_entry.grid(row=0, column=1, pady=10)
            diag_entry.insert(0, last_record.diagnosis.name)

            tk.Label(edit_win, text="Дата приёма (ДД.ММ.ГГГГ):", bg="#F3F6FA").grid(row=1, column=0, sticky="w", padx=15, pady=10)
            date_entry = ttk.Entry(edit_win, width=40)
            date_entry.grid(row=1, column=1, pady=10)

            date_str = last_record.visit_date.strftime("%d.%m.%Y") if hasattr(last_record.visit_date, 'strftime') else str(last_record.visit_date)
            date_entry.insert(0, date_str)

            tk.Label(edit_win, text="Примечания:", bg="#F3F6FA").grid(row=2, column=0, sticky="nw", padx=15, pady=10)
            notes_text = tk.Text(edit_win, width=40, height=5)
            notes_text.grid(row=2, column=1, pady=10)
            notes_text.insert("1.0", last_record.notes)

            def save_changes():
                new_diag_name = diag_entry.get().strip()
                new_date_str = date_entry.get().strip()
                new_notes = notes_text.get("1.0", tk.END).strip()

                if not new_diag_name:
                    messagebox.showwarning("Ошибка", "Диагноз не может быть пустым.", parent=edit_win)
                    return

                try:
                    new_date = datetime.strptime(new_date_str, "%d.%m.%Y").date()
                    if new_date > date.today():
                        raise ValueError("Дата не может быть в будущем.")
                except ValueError as e:
                    messagebox.showwarning("Ошибка", f"Неверная дата. Введите в формате ДД.ММ.ГГГГ (и не в будущем).\nДетали: {e}", parent=edit_win)
                    return

                db3 = Database()
                try:
                    with db3.cursor() as cur:
                        cur.execute("SELECT disease_id, name FROM diseases WHERE LOWER(name) = LOWER(%s)", (new_diag_name,))
                        row = cur.fetchone()

                        if row:
                            disease_id = row["disease_id"]
                        else:
                            cur.execute("INSERT INTO diseases (name) VALUES (%s) RETURNING disease_id", (new_diag_name,))
                            disease_id = cur.fetchone()["disease_id"]

                        cur.execute(
                            """
                            UPDATE medical_records 
                            SET disease_id = %s, notes = %s, visit_date = %s 
                            WHERE record_id = %s
                            """,
                            (disease_id, new_notes, new_date, last_record.record_id)
                        )

                    db3.commit()

                except Exception as e:
                    if db3: db3.rollback()
                    show_error_dialog(edit_win, e, title="Ошибка сохранения")
                    return
                finally:
                    if db3: db3.close()

                edit_win.destroy()
                refresh_text()
                messagebox.showinfo("Успех", "Данные обновлены!", parent=win)

            make_button(edit_win, "Сохранить", save_changes).grid(row=3, column=0, columnspan=2, pady=20)

        btn_frame = tk.Frame(win, bg="#F3F6FA")
        btn_frame.pack(fill="x", pady=10, padx=12)

        make_button(btn_frame, "Копировать", copy_to_clipboard).pack(side="left", padx=5)
        make_button(btn_frame, "Сохранить в PDF", save_to_pdf).pack(side="left", padx=5)
        make_button(btn_frame, "Изменить", edit_record).pack(side="left", padx=5)
        make_button(btn_frame, "Закрыть", win.destroy, bg="#64748B").pack(side="right", padx=5)

    def show_disease_stats(self):
        db = Database()
        try:
            service = AdminQueryService(ClinicRegistry(db))
            stats = service.disease_statistics()
        except Exception as e:
            show_error_dialog(self, e)
            return
        finally:
            db.close()
        create_table_window(
            self, "Статистика заболеваний",
            ("Заболевание", "Количество"),
            [(name, count) for name, count in stats.items()],
        )