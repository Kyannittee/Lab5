import re


def validate_username(username):
    """Проверка логина: только латиница и цифры, минимум 5 символов"""
    if not username or len(username) < 5:
        return False, "Логин должен содержать минимум 5 символов"
    if not re.match(r'^[a-zA-Z0-9]+$', username):
        return False, "Логин может содержать только латинские буквы и цифры"
    return True, ""


def validate_password(password):
    """Проверка пароля по всем требованиям"""
    if not password:
        return False, "Пароль не может быть пустым"
    if len(password) < 8:
        return False, "Пароль должен содержать минимум 8 символов"
    if len(password) > 128:
        return False, "Пароль должен содержать не более 128 символов"

    # Проверка наличия заглавной и строчной буквы
    if not re.search(r'[A-ZА-Я]', password):
        return False, "Пароль должен содержать хотя бы одну заглавную букву"
    if not re.search(r'[a-zа-я]', password):
        return False, "Пароль должен содержать хотя бы одну строчную букву"

    # Проверка наличия цифры
    if not re.search(r'[0-9]', password):
        return False, "Пароль должен содержать хотя бы одну цифру"

    # Проверка на пробелы
    if ' ' in password:
        return False, "Пароль не должен содержать пробелов"

    # Проверка допустимых символов
    allowed_chars = r'^[a-zA-Zа-яА-Я0-9~!?@#$%^&*_\-+()\[\]{}><\/\\|"\'.,:;]+$'
    if not re.match(allowed_chars, password):
        return False, "Пароль содержит недопустимые символы"

    return True, ""



