
import xml.etree.ElementTree as ET
from tkinter import filedialog, messagebox


def export_to_xml(patients):
    """Сохраняет список пациентов в XML-файл."""
    path = filedialog.asksaveasfilename(
        title="Экспорт пациентов в XML",
        defaultextension=".xml",
        filetypes=[("XML-файлы", "*.xml")]
    )

    if not path:
        return

    try:
        root = ET.Element("patients")

        for patient in patients:
            patient_id, full_name, birth_date, diagnosis = patient

            item = ET.SubElement(root, "patient")
            ET.SubElement(item, "id").text = str(patient_id)
            ET.SubElement(item, "full_name").text = str(full_name)
            ET.SubElement(item, "birth_date").text = str(birth_date)
            ET.SubElement(item, "diagnosis").text = str(diagnosis)

        tree = ET.ElementTree(root)
        ET.indent(tree, space="    ")
        tree.write(path, encoding="utf-8", xml_declaration=True)

        messagebox.showinfo("Экспорт", "Данные успешно сохранены в XML.")

    except (OSError, TypeError, ValueError) as error:
        messagebox.showerror("Ошибка экспорта", str(error))


def import_from_xml():
    """Читает пациентов из XML-файла."""
    path = filedialog.askopenfilename(
        title="Импорт пациентов из XML",
        filetypes=[("XML-файлы", "*.xml")]
    )

    if not path:
        return None

    try:
        tree = ET.parse(path)
        root = tree.getroot()

        if root.tag != "patients":
            raise ValueError("Корневой элемент должен называться patients.")

        patients = []

        for item in root.findall("patient"):
            full_name = item.findtext("full_name", "").strip()
            birth_date = item.findtext("birth_date", "").strip()
            diagnosis = item.findtext("diagnosis", "").strip()

            if not full_name:
                raise ValueError("У одного из пациентов отсутствует ФИО.")

            patients.append((
                "",
                full_name,
                birth_date,
                diagnosis
            ))

        return patients

    except (ET.ParseError, OSError, ValueError) as error:
        messagebox.showerror("Ошибка импорта", str(error))
        return None
