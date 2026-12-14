import re
from datetime import datetime, date


class ClinicException(Exception):
    """Базовое исключение медицинского реестра."""
    pass


class DatabaseException(ClinicException):
    """Ошибка работы с базой данных."""
    pass


class ValidationException(ClinicException):
    """Ошибка проверки введённых данных."""
    pass


class PatientNotFoundException(ClinicException):
    """Пациент не найден."""
    pass


class XMLImportException(ClinicException):
    """Ошибка импорта данных из XML."""
    pass


def validate_full_name(full_name):
    if not full_name or not full_name.strip():
        raise ValidationException("Поле ФИО не может быть пустым.")

    # Очищаем от лишних пробелов
    full_name = " ".join(full_name.split())

    if not re.fullmatch(r"[А-Яа-яЁё]+(?:[ -][А-Яа-яЁё]+)*", full_name):
        raise ValidationException(
            "ФИО должно содержать только русские буквы, пробелы и дефисы."
        )

    # Проверка на минимум 2 слова (Фамилия и Имя)
    if len(full_name.split()) < 2:
        raise ValidationException(
            "ФИО должно состоять из фамилии, имени и отчества (при наличии)."
        )

    # Автоматическое форматирование: первая буква заглавная, остальные строчные
    formatted_name = " ".join(word.capitalize() for word in full_name.split())
    return formatted_name


def validate_birth_date(birth_date):
    if not birth_date or not birth_date.strip():
        raise ValidationException("Поле «Дата рождения» не может быть пустым.")

    try:
        parsed_date = datetime.strptime(birth_date.strip(), "%d.%m.%Y").date()
    except ValueError:
        raise ValidationException("Дата рождения должна быть в формате ДД.ММ.ГГГГ.")

    # Проверка: не в будущем
    if parsed_date > date.today():
        raise ValidationException("Дата рождения не может быть в будущем.")

    # Проверка: не раньше 1950 года
    if parsed_date.year < 1950:
        raise ValidationException("Дата рождения не может быть раньше 1950 года.")

    return parsed_date


def validate_diagnosis(diagnosis):
    if diagnosis is None:
        return ""
    diagnosis = diagnosis.strip()
    if diagnosis and not re.fullmatch(r"[А-Яа-яЁёA-Za-z0-9 -]+", diagnosis):
        raise ValidationException(
            "Диагноз может содержать буквы, цифры, пробелы и дефисы."
        )
    if diagnosis:
        diagnosis = diagnosis.capitalize()
    return diagnosis


def validate_patient_data(full_name, birth_date, diagnosis=""):
    return {
        "full_name": validate_full_name(full_name),
        "birth_date": validate_birth_date(birth_date),
        "diagnosis": validate_diagnosis(diagnosis),
    }


def validate_doctor_data(full_name, birth_date, specialization):
    full_name = validate_full_name(full_name)
    birth_date = validate_birth_date(birth_date)
    specialization = (specialization or "").strip()
    if not specialization:
        raise ValidationException("Поле «Специализация» не может быть пустым.")
    if not re.fullmatch(r"[А-Яа-яЁёA-Za-z -]+", specialization):
        raise ValidationException(
            "Специализация может содержать только буквы, пробелы и дефисы."
        )
    specialization = specialization.capitalize()
    return {
        "full_name": full_name,
        "birth_date": birth_date,
        "specialization": specialization,
    }


def validate_schedule_data(room_number, day_of_week, start_time, end_time):
    # Проверка кабинета
    room_number = str(room_number).strip()
    if not room_number or not room_number.isdigit():
        raise ValidationException("Номер кабинета должен быть числом.")

    room_int = int(room_number)

    # Диапазоны: 101-130, 201-230, 301-330
    valid_room = (
            (101 <= room_int <= 130) or
            (201 <= room_int <= 230) or
            (301 <= room_int <= 330)
    )

    if not valid_room:
        raise ValidationException("Номер кабинета должен быть в одном из диапазонов: 101-130, 201-230, 301-330.")

    # Проверка дня недели
    day_of_week = (day_of_week or "").strip()
    if not day_of_week:
        raise ValidationException("Выберите день недели.")

    # Проверка времени
    try:
        start = datetime.strptime(start_time.strip(), "%H:%M").time()
        end = datetime.strptime(end_time.strip(), "%H:%M").time()
    except ValueError:
        raise ValidationException("Время должно быть в формате ЧЧ:ММ (например, 09:00).")

    if start >= end:
        raise ValidationException("Время начала должно быть строго меньше времени окончания.")

    # Проверка длительности (только МИНИМУМ 1.5 часа = 90 минут)
    start_dt = datetime.combine(date.today(), start)
    end_dt = datetime.combine(date.today(), end)
    duration_minutes = (end_dt - start_dt).total_seconds() / 60

    if duration_minutes < 89.9:
        raise ValidationException("Минимальная длительность приёма — 1 час 30 минут.")

    # Ограничение по времени (будни до 22:00, выходные до 20:00)
    weekend_days = ["Суббота", "Воскресенье"]
    if day_of_week in weekend_days:
        if end.hour > 20 or (end.hour == 20 and end.minute > 0):
            raise ValidationException("В выходные дни приём должен заканчиваться не позже 20:00.")
    else:
        if end.hour > 22 or (end.hour == 22 and end.minute > 0):
            raise ValidationException("В будние дни приём должен заканчиваться не позже 22:00.")

    return {
        "room_number": room_int,
        "day_of_week": day_of_week,
        "start_time": start,
        "end_time": end,
    }