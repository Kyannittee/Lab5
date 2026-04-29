from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Role, VisitLog
from forms import validate_password, validate_username
from decorators import check_rights
from reports import reports_bp
import secrets
from datetime import datetime

# создаем app
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)  # ключ для сессий
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Инициализируем расширения
db.init_app(app)

# Настройка Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Для доступа к этой странице необходимо войти в систему.'
login_manager.login_message_category = 'warning'

app.register_blueprint(reports_bp)  # для маршрутов

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.before_request #регистрирует функцию для выполнения перед каждым запросом к приложению Flask
def log_visit():
    """Логирование каждого посещения страницы"""
    # Не логируем статические файлы и сам журнал
    if request.path.startswith('/static') or request.path == '/favicon.ico':
        return

    # Создаем запись в логе
    log = VisitLog(
        path=request.path,
        user_id=current_user.id if current_user.is_authenticated else None
    )
    db.session.add(log)
    db.session.commit()

@app.route('/')
def index():
    """Главная страница со списком пользователей"""
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('index.html',
                         title='Пользователи',
                         users=users,
                         current_user=current_user)


@app.route('/user/<int:user_id>')
@login_required
def view_user(user_id):
    user = User.query.get_or_404(user_id)

    # Если пользователь не админ, он может смотреть только себя (сложная логика)
    if current_user.role.name != 'admin' and current_user.id != user_id:
        flash('У вас недостаточно прав для просмотра этого профиля', 'danger')
        return redirect(url_for('index'))

    return render_template('view_user.html', user=user)


@app.route('/user/create', methods=['GET', 'POST'])
@login_required
@check_rights('admin')
def create_user():
    """Создание нового пользователя"""
    roles = Role.query.all()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        last_name = request.form.get('last_name', '').strip()
        first_name = request.form.get('first_name', '').strip()
        patronymic = request.form.get('patronymic', '').strip()
        role_id = request.form.get('role_id')

        errors = {}

        # Валидация
        if not username:
            errors['username'] = 'Логин не может быть пустым'
        else:
            is_valid, msg = validate_username(username)
            if not is_valid:
                errors['username'] = msg
            elif User.query.filter_by(username=username).first():
                errors['username'] = 'Пользователь с таким логином уже существует'

        is_valid, msg = validate_password(password)
        if not is_valid:
            errors['password'] = msg

        if not first_name:
            errors['first_name'] = 'Имя не может быть пустым'

        if errors:
            for field, msg in errors.items():
                flash(msg, 'danger')
            return render_template('create_user.html',
                                   title='Создание пользователя',
                                   roles=roles,
                                   form_data=request.form,
                                   errors=errors)

        # Создание пользователя
        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            last_name=last_name,
            first_name=first_name,
            patronymic=patronymic,
            role_id=role_id if role_id else None
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash(f'Пользователь {username} успешно создан!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при создании пользователя: {str(e)}', 'danger')

    return render_template('create_user.html',
                           title='Создание пользователя',
                           roles=roles,
                           form_data={},
                           errors={})


@app.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)

    # Проверка прав
    if current_user.role.name != 'admin' and current_user.id != user_id:
        flash('У вас недостаточно прав', 'danger')
        return redirect(url_for('index'))
    roles = Role.query.all()

    if request.method == 'POST':
        last_name = request.form.get('last_name', '').strip()
        first_name = request.form.get('first_name', '').strip()
        patronymic = request.form.get('patronymic', '').strip()
        role_id = request.form.get('role_id')

        errors = {}

        if not first_name:
            errors['first_name'] = 'Имя не может быть пустым'

        if errors:
            for field, msg in errors.items():
                flash(msg, 'danger')
            return render_template('edit_user.html',
                                   title='Редактирование пользователя',
                                   user=user,
                                   roles=roles,
                                   errors=errors)

        # Обновление данных
        user.last_name = last_name
        user.first_name = first_name
        user.patronymic = patronymic
        user.role_id = role_id if role_id else None

        try:
            db.session.commit()
            flash(f'Пользователь {user.username} успешно обновлен!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при обновлении пользователя: {str(e)}', 'danger')

    return render_template('edit_user.html',
                           title='Редактирование пользователя',
                           user=user,
                           roles=roles,
                           errors={})


@app.route('/user/<int:user_id>/delete', methods=['POST'])
@login_required
@check_rights('admin')
def delete_user(user_id):
    """Удаление пользователя"""
    user = User.query.get_or_404(user_id)

    # Не даем удалить самого себя
    if user.id == current_user.id:
        flash('Вы не можете удалить свою собственную учетную запись!', 'danger')
        return redirect(url_for('index'))

    username = user.username

    try:
        db.session.delete(user)
        db.session.commit()
        flash(f'Пользователь {username} успешно удален!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении пользователя: {str(e)}', 'danger')

    return redirect(url_for('index'))


@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Смена пароля текущего пользователя"""
    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        errors = {}

        # Проверка старого пароля
        if not check_password_hash(current_user.password_hash, old_password):
            errors['old_password'] = 'Неверный текущий пароль'

        # Проверка нового пароля
        is_valid, msg = validate_password(new_password)
        if not is_valid:
            errors['new_password'] = msg

        # Проверка совпадения паролей
        if new_password != confirm_password:
            errors['confirm_password'] = 'Пароли не совпадают'

        if errors:
            for field, msg in errors.items():
                flash(msg, 'danger')
            return render_template('change_password.html',
                                   title='Смена пароля',
                                   errors=errors)

        # Смена пароля
        current_user.password_hash = generate_password_hash(new_password)

        try:
            db.session.commit()
            flash('Пароль успешно изменен!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при смене пароля: {str(e)}', 'danger')

    return render_template('change_password.html',
                           title='Смена пароля',
                           errors={})


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash('Вы успешно вошли в систему!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Неверный логин или пароль', 'danger')

    return render_template('login.html', title='Вход')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


# Инициализация БД
with app.app_context():
    # Создаем все таблицы
    db.create_all()
    print("Таблицы созданы")

    # Создаем роли, если их нет
    if not Role.query.first():
        roles = [
            Role(name='admin', description='Администратор'),
            Role(name='user', description='Обычный пользователь')
        ]
        db.session.add_all(roles)
        db.session.commit()
        print("Роли созданы")

    # Создаем первого пользователя, если нет ни одного пользователя
    if not User.query.first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            first_name='Главный',
            last_name='Администратор',
            role_id=1
        )
        db.session.add(admin)
        db.session.commit()
        print("Первый пользователь создан: admin / admin123")
    else:
        print("Пользователи уже есть в базе")


if __name__ == '__main__':
    app.run(debug=True)



