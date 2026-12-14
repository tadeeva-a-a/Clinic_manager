import tempfile
import unittest
from pathlib import Path

from reports import read_patients_xml, generate_pdf_report


class TestReadPatientsXML(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.xml_path = Path(self.temp_dir.name) / "patients.xml"

    def write_xml(self, content):
        self.xml_path.write_text(content, encoding="utf-8")
        return str(self.xml_path)

    def test_reads_valid_xml(self):
        path = self.write_xml(
            '<?xml version="1.0" encoding="utf-8"?>'
            '<patients><patient><id>1</id>'
            '<full_name>Иванов Иван Иванович</full_name>'
            '<birth_date>15.08.2007</birth_date>'
            '<diagnosis>ОРВИ</diagnosis><doctor_id>2</doctor_id>'
            '</patient></patients>'
        )
        patients = read_patients_xml(path)
        self.assertEqual(len(patients), 1)
        self.assertEqual(patients[0]["id"], "1")
        self.assertEqual(patients[0]["full_name"], "Иванов Иван Иванович")
        self.assertEqual(patients[0]["diagnosis"], "ОРВИ")
        self.assertEqual(patients[0]["doctor_id"], "2")

    def test_wrong_root_element(self):
        path = self.write_xml("<records></records>")
        with self.assertRaisesRegex(ValueError, "корневой элемент"):
            read_patients_xml(path)

    def test_empty_patients(self):
        path = self.write_xml("<patients></patients>")
        with self.assertRaisesRegex(ValueError, "нет записей"):
            read_patients_xml(path)

    def test_malformed_xml(self):
        path = self.write_xml("<patients><patient></patients>")
        with self.assertRaisesRegex(ValueError, "Не удалось прочитать XML"):
            read_patients_xml(path)

    def test_missing_file(self):
        missing = str(Path(self.temp_dir.name) / "missing.xml")
        with self.assertRaisesRegex(ValueError, "Не удалось прочитать XML"):
            read_patients_xml(missing)


class TestGeneratePDFReport(unittest.TestCase):
    def test_empty_patient_list(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "empty.pdf"
            with self.assertRaisesRegex(ValueError, "Нет данных"):
                generate_pdf_report([], str(output))
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
