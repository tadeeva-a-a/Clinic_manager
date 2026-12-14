import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import xml.etree.ElementTree as ET
import logging
from datetime import date, datetime
import threading
import webbrowser
from pathlib import Path

from services.clinic_registry import ClinicRegistry
from services.admin_queries import AdminQueryService

from database.db import Database
from Exceptions import (
    ClinicException,
    DatabaseException,
    ValidationException,
    PatientNotFoundException,
    XMLImportException,
    validate_patient_data,
)

from reports import read_patients_xml, generate_pdf_report


logger = logging.getLogger(__name__)


class ClinicInterface(tk.Tk):
    """Точка входа приложения «Медицинский реестр»."""
    import logging
    from ui.main_window import ClinicInterface
    from logging_config import setup_logging

    logger = logging.getLogger(__name__)

    if __name__ == "__main__":
        setup_logging()
        logger.info("Запуск графического приложения")
        app = ClinicInterface()
        app.mainloop()

if __name__ == "__main__":
    from logging_config import setup_logging
    setup_logging()
    logger.info("Запуск графического приложения")
    app = ClinicInterface()
    app.mainloop()