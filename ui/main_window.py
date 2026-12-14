"""Главное окно приложения, собирающее все миксины."""
import tkinter as tk
from tkinter import ttk
import logging

from ui.utils import make_button
from ui.patient_view import PatientMixin
from ui.doctor_view import DoctorMixin
from ui.schedule_view import ScheduleMixin
from ui.reports_view import ReportsMixin
from ui.disease_view import DiseaseMixin

logger = logging.getLogger(__name__)


class ClinicInterface(
    PatientMixin,
    DoctorMixin,
    ScheduleMixin,
    ReportsMixin,
    DiseaseMixin,
    tk.Tk,
):
    def __init__(self):
        super().__init__()
        logger.info("Открыто главное окно приложения")
        self.title("Медицинский реестр — пациенты")
        self.geometry("1100x680")
        self.minsize(900, 550)
        self.configure(bg="#F3F6FA")

        self.patients = []
        self.patient_ids = []
        self.doctors_dict = {}
        self.search_type = tk.StringVar(value="ФИО")

        self._setup_styles()
        self._build_interface()
        self.load_patients_from_db()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview", background="white", foreground="#253247",
            rowheight=30, fieldbackground="white", font=("Arial", 10),
        )
        style.configure(
            "Treeview.Heading", background="#E6EDF5",
            foreground="#253247", font=("Arial", 10, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", "#CFE2FF")],
            foreground=[("selected", "#172B4D")],
        )

    def _build_interface(self):
        header = tk.Frame(self, bg="#243B64", height=90)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="Медицинский реестр",
            font=("Arial", 21, "bold"), bg="#243B64", fg="white",
        ).pack(anchor="w", padx=25, pady=(16, 0))
        tk.Label(
            header, text="Управление сведениями о пациентах",
            font=("Arial", 10), bg="#243B64", fg="#DCE7F7",
        ).pack(anchor="w", padx=27, pady=(3, 0))

        main = tk.Frame(self, bg="#F3F6FA")
        main.pack(fill="both", expand=True, padx=22, pady=18)

        search_frame = tk.Frame(main, bg="#F3F6FA")
        search_frame.pack(fill="x", pady=(0, 12))
        tk.Label(
            search_frame, text="Поиск:",
            font=("Arial", 10, "bold"), bg="#F3F6FA", fg="#253247",
        ).pack(side="left", padx=(0, 8))
        ttk.Combobox(
            search_frame, textvariable=self.search_type,
            values=["ФИО", "Диагноз"], state="readonly", width=12,
        ).pack(side="left", padx=(0, 8))
        self.search_entry = ttk.Entry(search_frame, width=35)
        self.search_entry.pack(side="left", padx=(0, 8))
        self.search_entry.bind("<Return>", lambda e: self.search_patients())
        make_button(search_frame, "Найти", self.search_patients).pack(side="left", padx=3)
        make_button(search_frame, "Сбросить", self.reset_search).pack(side="left", padx=3)

        table_frame = tk.Frame(main, bg="white")
        table_frame.pack(fill="both", expand=True)
        columns = ("id", "full_name", "birth_date", "diagnosis", "doctor")
        self.table = ttk.Treeview(
            table_frame, columns=columns, show="headings", selectmode="browse",
        )
        for col, title, w, anc in [
            ("id", "ID", 55, "center"),
            ("full_name", "ФИО пациента", 250, "w"),
            ("birth_date", "Дата рождения", 130, "center"),
            ("diagnosis", "Диагноз", 230, "w"),
            ("doctor", "Лечащий врач", 260, "w"),
        ]:
            self.table.heading(col, text=title)
            self.table.column(col, width=w, anchor=anc)

        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        actions = tk.Frame(main, bg="#F3F6FA")
        actions.pack(fill="x", pady=(14, 5))

        for label, cmd in [
            ("Добавить пациента", self.add_patient),
            ("Редактировать", self.edit_patient),
            ("Удалить", self.delete_patient),
            ("Импорт XML", self.import_xml),
            ("Экспорт XML", self.export_xml),
            ("PDF-отчёт", self.create_pdf_report),
            ("Обновить", self.load_patients_from_db),
        ]:
            make_button(actions, label, cmd).pack(side="left", padx=(0, 7), pady=3)

        self.count_label = tk.Label(
            main, text="Количество пациентов: 0",
            bg="#F3F6FA", fg="#64748B", font=("Arial", 9),
        )
        self.count_label.pack(anchor="w", pady=(8, 0))

        admin = tk.Frame(main, bg="#F3F6FA")
        admin.pack(fill="x", pady=(14, 4))
        tk.Label(
            admin, text="Администратор:",
            bg="#F3F6FA", fg="#253247", font=("Arial", 10, "bold"),
        ).pack(side="left", padx=(0, 8))

        for label, cmd in [
            ("Список врачей", self.show_doctors_report),
            ("График работы", self.show_schedule_report),
            ("Справка о болезни", self.show_certificate),
            ("Статистика", self.show_disease_stats),
            ("Управление врачами", self.show_doctors_manager),
            ("Управление расписанием", self.show_schedules_manager),
        ]:
            make_button(admin, label, cmd).pack(side="left", padx=(0, 4), pady=2)