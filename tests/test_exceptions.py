import unittest
from datetime import date, timedelta

from Exceptions import (
    ValidationException,
    validate_full_name,
    validate_birth_date,
    validate_diagnosis,
    validate_patient_data,
)


class TestPatientValidation(unittest.TestCase):
    def test_valid_full_name(self):
        self.assertEqual(validate_full_name("  Иванов Иван Иванович  "),
                         "Иванов Иван Иванович")

    def test_empty_full_name(self):
        with self.assertRaises(ValidationException):
            validate_full_name("   ")

    def test_full_name_with_digits(self):
        with self.assertRaises(ValidationException):
            validate_full_name("Иванов Иван 123")

    def test_valid_birth_date(self):
        self.assertEqual(validate_birth_date("15.08.2007"), date(2007, 8, 15))

    def test_invalid_calendar_date(self):
        with self.assertRaises(ValidationException):
            validate_birth_date("31.02.2007")

    def test_future_birth_date(self):
        future = (date.today() + timedelta(days=1)).strftime("%d.%m.%Y")
        with self.assertRaises(ValidationException):
            validate_birth_date(future)

    def test_empty_diagnosis_is_allowed(self):
        self.assertEqual(validate_diagnosis("   "), "")

    def test_diagnosis_with_forbidden_symbols(self):
        with self.assertRaises(ValidationException):
            validate_diagnosis("ОРВИ!!!")

    def test_validate_patient_data(self):
        result = validate_patient_data(
            "Петров Петр Петрович", "10.05.2006", "ОРВИ"
        )
        self.assertEqual(result["full_name"], "Петров Петр Петрович")
        self.assertEqual(result["birth_date"], date(2006, 5, 10))
        self.assertEqual(result["diagnosis"], "ОРВИ")


if __name__ == "__main__":
    unittest.main(verbosity=2)
