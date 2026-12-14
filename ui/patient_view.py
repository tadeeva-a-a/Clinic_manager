"""Управление пациентами (CRUD, поиск, импорт/экспорт XML, PDF)."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import xml.etree.ElementTree as ET
import logging
from datetime import date, datetime

from database.db import Database
from Exceptions import (
    ClinicException,
    DatabaseException,
    ValidationException,
    PatientNotFoundException,
    XMLImportException,
    validate_patient_data,
)
from ui.utils import make_button, show_error_dialog

logger = logging.getLogger(__name__)


class PatientMixin:
    """Миксин с методами для работы с пациентами."""

    def load_patients_from_db(self):
        logger.debug("Начата загрузка пациентов из БД")
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            cursor.execute("""
                SELECT
                    p.patient_id AS id,
                    pe.full_name,
                    pe.birth_date,
                    COALESCE(latest_disease.name, '') AS diagnosis,
                    latest.doctor_id,
                    CASE
                        WHEN doctor_person.full_name IS NOT NULL
                        THEN doctor_person.full_name || ' — ' ||
                             doctors.specialization
                        ELSE ''
                    END AS doctor_display
                FROM patients p
                JOIN persons pe ON pe.person_id = p.patient_id
                LEFT JOIN LATERAL (
                    SELECT mr2.doctor_id, mr2.disease_id
                    FROM medical_records mr2
                    WHERE mr2.patient_id = p.patient_id
                    ORDER BY mr2.visit_date DESC, mr2.record_id DESC
                    LIMIT 1
                ) latest ON TRUE
                LEFT JOIN diseases latest_disease
                    ON latest_disease.disease_id = latest.disease_id
                LEFT JOIN doctors
                    ON doctors.doctor_id = latest.doctor_id
                LEFT JOIN persons doctor_person
                    ON doctor_person.person_id = doctors.doctor_id
                ORDER BY p.patient_id
            """)
            rows = cursor.fetchall()
            self.patients = [dict(row) for row in rows]
            logger.info("Список пациентов загружен: %d записей", len(self.patients))
            self.fill_table(self.patients)
        except Exception as e:
            show_error_dialog(self, e)
        finally:
            if db:
                db.close()

    def fill_table(self, patients):
        for item in self.table.get_children():
            self.table.delete(item)
        self.patient_ids = []
        for patient in patients:
            patient_id = patient["id"]
            self.patient_ids.append(patient_id)
            birth = patient.get("birth_date")
            if isinstance(birth, (date, datetime)):
                birth = birth.strftime("%d.%m.%Y")
            elif birth is None:
                birth = ""
            else:
                birth = str(birth)

            self.table.insert("", "end", values=(
                patient_id,
                patient.get("full_name", ""),
                birth,
                patient.get("diagnosis", "") or "",
                patient.get("doctor_display", "") or "",
            ))
        self.count_label.config(text=f"Количество пациентов: {len(patients)}")

    def search_patients(self):
        logger.debug("Выполняется поиск пациентов")
        query = self.search_entry.get().strip().lower()
        field = self.search_type.get()
        if not query:
            self.fill_table(self.patients)
            return
        if field == "ФИО":
            results = [p for p in self.patients if query in str(p.get("full_name", "")).lower()]
        else:
            results = [p for p in self.patients if query in str(p.get("diagnosis", "")).lower()]
        self.fill_table(results)

    def reset_search(self):
        self.search_entry.delete(0, tk.END)
        self.fill_table(self.patients)

    def selected_patient(self):
        selection = self.table.selection()
        if not selection:
            raise PatientNotFoundException("Выберите пациента в таблице.")
        values = self.table.item(selection[0], "values")
        if not values:
            raise PatientNotFoundException("Не удалось получить данные пациента.")
        patient_id = int(values[0])
        for p in self.patients:
            if int(p["id"]) == patient_id:
                return p
        raise PatientNotFoundException(f"Пациент с ID {patient_id} не найден.")

    def load_doctors(self):
        logger.debug("Начата загрузка списка врачей")
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            cursor.execute("""
                SELECT d.doctor_id, pe.full_name, d.specialization
                FROM doctors d
                JOIN persons pe ON pe.person_id = d.doctor_id
                ORDER BY d.specialization, pe.full_name
            """)
            rows = cursor.fetchall()
            self.doctors_dict = {}
            for doctor in rows:
                display_name = f"{doctor['full_name']} — {doctor['specialization']}"
                if display_name in self.doctors_dict:
                    display_name += f" (ID {doctor['doctor_id']})"
                self.doctors_dict[display_name] = doctor["doctor_id"]
            if not self.doctors_dict:
                raise DatabaseException("В базе данных нет врачей.")
            return list(self.doctors_dict.keys())
        except ClinicException:
            raise
        except Exception as error:
            raise DatabaseException(f"Не удалось загрузить врачей: {error}") from error
        finally:
            if db:
                db.close()

    def choose_doctor_dialog(self):
        doctor_names = self.load_doctors()
        window = tk.Toplevel(self)
        window.title("Выбор врача")
        window.geometry("480x160")
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()
        window.configure(bg="#F3F6FA")
        tk.Label(
            window, text="Выберите врача:",
            bg="#F3F6FA", fg="#253247",
            font=("Arial", 10, "bold"),
        ).pack(padx=20, pady=(20, 10))
        combo = ttk.Combobox(window, values=doctor_names, state="readonly", width=52)
        combo.pack(padx=20, pady=5)
        combo.current(0)
        result = {"doctor_id": None}

        def confirm():
            selected = combo.get()
            if selected:
                result["doctor_id"] = self.doctors_dict[selected]
                window.destroy()

        make_button(window, "Выбрать", confirm).pack(pady=12)
        window.wait_window()
        return result["doctor_id"]

    def patient_form(self, title, patient=None):
        try:
            doctor_names = self.load_doctors()
        except ClinicException as error:
            show_error_dialog(self, error)
            return

        window = tk.Toplevel(self)
        window.title(title)
        window.geometry("590x350")
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()
        window.configure(bg="#F3F6FA")
        tk.Label(
            window, text=title,
            font=("Arial", 15, "bold"),
            bg="#F3F6FA", fg="#243B64",
        ).pack(pady=(18, 12))
        form = tk.Frame(window, bg="#F3F6FA")
        form.pack(fill="x", padx=25)

        tk.Label(form, text="ФИО:", bg="#F3F6FA").grid(row=0, column=0, sticky="w", pady=7)
        name_entry = ttk.Entry(form, width=48)
        name_entry.grid(row=0, column=1, pady=7)

        tk.Label(form, text="Дата рождения (ДД.ММ.ГГГГ):", bg="#F3F6FA").grid(row=1, column=0, sticky="w", pady=7)
        birth_entry = ttk.Entry(form, width=48)
        birth_entry.grid(row=1, column=1, pady=7)

        tk.Label(form, text="Диагноз:", bg="#F3F6FA").grid(row=2, column=0, sticky="w", pady=7)
        diagnosis_entry = ttk.Entry(form, width=48)
        diagnosis_entry.grid(row=2, column=1, pady=7)

        tk.Label(form, text="Врач:", bg="#F3F6FA").grid(row=3, column=0, sticky="w", pady=7)
        doctor_combo = ttk.Combobox(form, values=doctor_names, state="readonly", width=45)
        doctor_combo.grid(row=3, column=1, pady=7)

        if patient:
            name_entry.insert(0, patient.get("full_name", ""))
            birth = patient.get("birth_date")
            if isinstance(birth, (date, datetime)):
                birth = birth.strftime("%d.%m.%Y")
            elif birth is None:
                birth = ""
            else:
                birth = str(birth)

            birth_entry.insert(0, birth)
            diagnosis_entry.insert(0, patient.get("diagnosis", "") or "")
            current_doctor_id = patient.get("doctor_id")
            for display_name, doctor_id in self.doctors_dict.items():
                if doctor_id == current_doctor_id:
                    doctor_combo.set(display_name)
                    break
        if not doctor_combo.get() and doctor_names:
            doctor_combo.current(0)

        def save():
            try:
                data = validate_patient_data(
                    name_entry.get(),
                    birth_entry.get(),
                    diagnosis_entry.get(),
                )
                selected_doctor = doctor_combo.get()
                if not selected_doctor:
                    raise ValidationException("Выберите врача.")
                doctor_id = self.doctors_dict[selected_doctor]
                if patient is None:
                    self.insert_patient(data, doctor_id)
                else:
                    self.update_patient(patient["id"], data, doctor_id)
                window.destroy()
                self.load_patients_from_db()
            except ClinicException as error:
                show_error_dialog(self, error)
            except Exception as error:
                logger.exception("Ошибка сохранения пациента")
                show_error_dialog(self, error, title="Ошибка")

        make_button(window, "Сохранить", save).pack(pady=18)

    def add_patient(self):
        self.patient_form("Добавление пациента")

    def edit_patient(self):
        try:
            patient = self.selected_patient()
            self.patient_form("Редактирование пациента", patient)
        except ClinicException as error:
            show_error_dialog(self, error)

    def insert_patient(self, data, doctor_id):
        logger.info("Начато добавление нового пациента")
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            cursor.execute(
                """
                INSERT INTO persons (full_name, birth_date)
                VALUES (%s, %s)
                RETURNING person_id
                """,
                (data["full_name"], data["birth_date"]),
            )
            person = cursor.fetchone()
            patient_id = person["person_id"]
            cursor.execute("INSERT INTO patients (patient_id) VALUES (%s)", (patient_id,))
            self.save_diagnosis(cursor, patient_id, doctor_id, data["diagnosis"])
            db.commit()
            logger.info("Пациент успешно добавлен. ID: %s", patient_id)
        except Exception as error:
            if db:
                db.rollback()
            logger.exception("Не удалось добавить пациента")
            if isinstance(error, ClinicException):
                raise
            raise DatabaseException(f"Не удалось добавить пациента: {error}") from error
        finally:
            if db:
                db.close()

    def update_patient(self, patient_id, data, doctor_id):
        logger.info("Начато изменение данных пациента. ID: %s", patient_id)
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            cursor.execute(
                "UPDATE persons SET full_name = %s, birth_date = %s WHERE person_id = %s",
                (data["full_name"], data["birth_date"], patient_id),
            )
            if cursor.rowcount == 0:
                raise PatientNotFoundException(f"Пациент с ID {patient_id} не найден.")
            self.update_diagnosis(cursor, patient_id, doctor_id, data["diagnosis"])
            db.commit()
            logger.info("Данные пациента изменены. ID: %s", patient_id)
        except Exception as error:
            if db:
                db.rollback()
            logger.exception("Не удалось изменить пациента с ID %s", patient_id)
            if isinstance(error, ClinicException):
                raise
            raise DatabaseException(f"Не удалось изменить пациента: {error}") from error
        finally:
            if db:
                db.close()

    @staticmethod
    def save_diagnosis(cursor, patient_id, doctor_id, diagnosis):
        diagnosis = (diagnosis or "").strip()
        if not diagnosis:
            return
        cursor.execute("SELECT disease_id FROM diseases WHERE LOWER(name) = LOWER(%s)", (diagnosis,))
        disease = cursor.fetchone()
        if disease:
            disease_id = disease["disease_id"]
        else:
            cursor.execute(
                "INSERT INTO diseases (name) VALUES (%s) RETURNING disease_id",
                (diagnosis,),
            )
            disease_id = cursor.fetchone()["disease_id"]
        cursor.execute(
            """
            INSERT INTO medical_records
                (patient_id, doctor_id, disease_id, visit_date, notes)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (patient_id, doctor_id, disease_id, date.today(), ""),
        )

    @staticmethod
    def update_diagnosis(cursor, patient_id, doctor_id, diagnosis):
        diagnosis = (diagnosis or "").strip()
        cursor.execute(
            """
            SELECT record_id FROM medical_records
            WHERE patient_id = %s
            ORDER BY visit_date DESC, record_id DESC
            LIMIT 1
            """,
            (patient_id,),
        )
        record = cursor.fetchone()
        if not diagnosis:
            if record:
                cursor.execute("DELETE FROM medical_records WHERE record_id = %s", (record["record_id"],))
            return
        cursor.execute("SELECT disease_id FROM diseases WHERE LOWER(name) = LOWER(%s)", (diagnosis,))
        disease = cursor.fetchone()
        if disease:
            disease_id = disease["disease_id"]
        else:
            cursor.execute("INSERT INTO diseases (name) VALUES (%s) RETURNING disease_id", (diagnosis,))
            disease_id = cursor.fetchone()["disease_id"]
        if record:
            cursor.execute(
                "UPDATE medical_records SET disease_id = %s, doctor_id = %s WHERE record_id = %s",
                (disease_id, doctor_id, record["record_id"]),
            )
        else:
            cursor.execute(
                """
                INSERT INTO medical_records
                    (patient_id, doctor_id, disease_id, visit_date, notes)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (patient_id, doctor_id, disease_id, date.today(), ""),
            )

    def delete_patient(self):
        try:
            patient = self.selected_patient()
            if not messagebox.askyesno("Подтверждение", f"Удалить пациента «{patient['full_name']}»?", parent=self):
                return
            self.delete_patient_from_db(patient["id"])
            self.load_patients_from_db()
        except ClinicException as error:
            show_error_dialog(self, error)

    def delete_patient_from_db(self, patient_id):
        logger.warning("Удаление пациента. ID: %s", patient_id)
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            cursor.execute("DELETE FROM medical_records WHERE patient_id = %s", (patient_id,))
            cursor.execute("DELETE FROM patients WHERE patient_id = %s", (patient_id,))
            if cursor.rowcount == 0:
                raise PatientNotFoundException(f"Пациент с ID {patient_id} не найден.")
            cursor.execute("DELETE FROM persons WHERE person_id = %s", (patient_id,))
            db.commit()
            logger.info("Пациент удалён. ID: %s", patient_id)
        except Exception as error:
            if db:
                db.rollback()
            logger.exception("Не удалось удалить пациента с ID %s", patient_id)
            if isinstance(error, ClinicException):
                raise
            raise DatabaseException(f"Не удалось удалить пациента: {error}") from error
        finally:
            if db:
                db.close()

    def export_xml(self):
        path = filedialog.asksaveasfilename(
            title="Экспорт пациентов в XML",
            defaultextension=".xml",
            filetypes=[("XML-файлы", "*.xml")],
        )
        if not path:
            return
        try:
            root = ET.Element("patients")
            for patient in self.patients:
                element = ET.SubElement(root, "patient")
                ET.SubElement(element, "id").text = str(patient["id"])
                ET.SubElement(element, "full_name").text = str(patient.get("full_name", ""))
                birth = patient.get("birth_date")
                if isinstance(birth, (date, datetime)):
                    birth = birth.strftime("%d.%m.%Y")
                else:
                    birth = str(birth) if birth else ""
                ET.SubElement(element, "birth_date").text = birth
                ET.SubElement(element, "diagnosis").text = str(patient.get("diagnosis", "") or "")
                ET.SubElement(element, "doctor_id").text = str(patient.get("doctor_id") or "")
            tree = ET.ElementTree(root)
            ET.indent(tree, space="    ")
            tree.write(path, encoding="utf-8", xml_declaration=True)
            logger.info("Экспорт XML завершён: %d записей", len(self.patients))
            messagebox.showinfo("Экспорт завершён", "Данные успешно экспортированы в XML.", parent=self)
        except OSError as error:
            logger.exception("Ошибка экспорта данных в XML")
            show_error_dialog(self, XMLImportException(f"Не удалось сохранить XML: {error}"))

    def create_pdf_report(self):
        from reports import read_patients_xml, generate_pdf_report
        xml_path = filedialog.askopenfilename(
            title="Выберите XML-файл с пациентами",
            filetypes=[("XML-файлы", "*.xml")],
        )
        if not xml_path:
            return
        try:
            patients = read_patients_xml(xml_path)
            pdf_path = filedialog.asksaveasfilename(
                title="Сохранить PDF-отчёт",
                defaultextension=".pdf",
                filetypes=[("PDF-файлы", "*.pdf")],
                initialfile="отчёт_по_пациентам.pdf",
            )
            if not pdf_path:
                return
            generate_pdf_report(patients, pdf_path)
            messagebox.showinfo("Отчёт сформирован", "PDF-отчёт успешно сохранён.", parent=self)
        except Exception as error:
            logger.exception("Ошибка формирования PDF")
            show_error_dialog(self, error, title="Ошибка формирования отчёта")

    def import_xml(self):
        path = filedialog.askopenfilename(
            title="Импорт пациентов из XML",
            filetypes=[("XML-файлы", "*.xml")],
        )
        if not path:
            return
        try:
            tree = ET.parse(path)
            root = tree.getroot()
            if root.tag != "patients":
                raise XMLImportException("Неверный формат XML: ожидается корневой элемент patients.")
            elements = root.findall("patient")
            if not elements:
                messagebox.showinfo("Импорт XML", "В XML-файле нет записей.", parent=self)
                return
            old_format = any(not element.findtext("doctor_id", "").strip() for element in elements)
            default_doctor_id = None
            if old_format:
                default_doctor_id = self.choose_doctor_dialog()
                if default_doctor_id is None:
                    return
            self.load_doctors()
            prepared = []
            for idx, element in enumerate(elements, start=1):
                try:
                    data = validate_patient_data(
                        element.findtext("full_name", ""),
                        element.findtext("birth_date", ""),
                        element.findtext("diagnosis", ""),
                    )
                except ValidationException as error:
                    raise XMLImportException(f"Запись №{idx}: {error}") from error
                doctor_id_text = element.findtext("doctor_id", "").strip()
                if doctor_id_text:
                    doctor_id = int(doctor_id_text)
                    if doctor_id not in self.doctors_dict.values():
                        raise XMLImportException(
                            f"Запись №{idx}: врач с ID {doctor_id} отсутствует."
                        )
                else:
                    doctor_id = default_doctor_id
                prepared.append((data, doctor_id))
        except ClinicException as error:
            show_error_dialog(self, error)
            return
        except (ET.ParseError, OSError, ValueError) as error:
            show_error_dialog(self, XMLImportException(f"Не удалось прочитать XML: {error}"))
            return

        replace = messagebox.askyesno(
            "Режим импорта",
            f"Найдено записей: {len(prepared)}.\n\n"
            f"Заменить всех существующих пациентов?\n\n"
            f"«Да»  — удалить текущих и залить новые.\n"
            f"«Нет» — добавить к существующим.",
            parent=self,
        )
        try:
            imported = self._import_all(prepared, replace)
        except ClinicException as error:
            show_error_dialog(self, error)
            return
        except Exception as error:
            logger.exception("Ошибка импорта XML")
            show_error_dialog(self, XMLImportException(f"Ошибка импорта XML: {error}"))
            return
        self.load_patients_from_db()
        messagebox.showinfo(
            "Импорт завершён",
            f"{'Заменено' if replace else 'Добавлено'} записей: {imported}",
            parent=self,
        )

    def _import_all(self, prepared, replace: bool) -> int:
        db = None
        try:
            db = Database()
            cursor = db.cursor()
            if replace:
                cursor.execute("DELETE FROM medical_records")
                cursor.execute("DELETE FROM patients")
                cursor.execute(
                    """
                    DELETE FROM persons
                    WHERE person_id NOT IN (SELECT doctor_id FROM doctors)
                    """
                )
            for data, doctor_id in prepared:
                cursor.execute(
                    """
                    INSERT INTO persons (full_name, birth_date)
                    VALUES (%s, %s)
                    RETURNING person_id
                    """,
                    (data["full_name"], data["birth_date"]),
                )
                person_id = cursor.fetchone()["person_id"]
                cursor.execute("INSERT INTO patients (patient_id) VALUES (%s)", (person_id,))
                self.save_diagnosis(cursor, person_id, doctor_id, data["diagnosis"])
            db.commit()
            return len(prepared)
        except Exception:
            if db:
                db.rollback()
            raise
        finally:
            if db:
                db.close()