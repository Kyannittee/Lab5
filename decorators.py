from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user


def check_rights(required_role):
    """Декоратор для проверки прав доступа по ролям"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Проверяем, есть ли у пользователя нужная роль
            if not current_user.is_authenticated:
                flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
                return redirect(url_for('index'))

            # Получаем роль пользователя
            user_role = current_user.role.name if current_user.role else ''

            # Проверяем права в зависимости от роли
            if required_role == 'admin' and user_role != 'admin':
                flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
                return redirect(url_for('index'))

            # Для обычных пользователей проверяем, что они редактируют себя
            if required_role == 'user' and 'user_id' in kwargs:
                if current_user.id != kwargs['user_id']:
                    flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
                    return redirect(url_for('index'))

            return func(*args, **kwargs)

        return wrapper

    return decorator