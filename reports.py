from flask import Blueprint, render_template, request, Response, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, VisitLog, User
from sqlalchemy import func
import csv
from io import StringIO

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/visits')
@login_required
def visit_log():
    """Журнал посещений с пагинацией"""
    page = request.args.get('page', 1, type=int)
    per_page = 20  # записей на странице

    if current_user.role.name == 'admin':
        query = VisitLog.query.order_by(VisitLog.created_at.desc())
    else:
        query = VisitLog.query.filter_by(user_id=current_user.id).order_by(VisitLog.created_at.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    logs = pagination.items

    return render_template('visit_log.html',
                           logs=logs,
                           pagination=pagination,
                           title='Журнал посещений')


@reports_bp.route('/export/users')
@login_required
def export_user_stats():
    """Экспорт статистики по пользователям в CSV"""
    if current_user.role.name != 'admin':
        flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
        return redirect(url_for('index'))

    stats = db.session.query(
        User,
        func.count(VisitLog.id).label('count')
    ).outerjoin(VisitLog, User.id == VisitLog.user_id
                ).group_by(User.id).order_by(func.count(VisitLog.id).desc()).all()

    # Создаем CSV с правильной кодировкой
    si = StringIO()

    import codecs
    si.write(codecs.BOM_UTF8.decode('utf-8'))

    cw = csv.writer(si, delimiter=',', quoting=csv.QUOTE_MINIMAL)
    cw.writerow(['Пользователь', 'Количество посещений'])

    for user, count in stats:
        if user and user.full_name and user.full_name.strip():
            username = user.full_name
        elif user:
            username = user.username
        else:
            username = "Неаутентифицированный пользователь"
        cw.writerow([username, count])

    output = si.getvalue()

    return Response(
        output,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=user_stats.csv'}
    )


@reports_bp.route('/stats/pages')
@login_required
def page_stats():
    """Статистика по страницам"""
    if current_user.role.name != 'admin':
        flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
        return redirect(url_for('index'))

    stats = db.session.query(
        VisitLog.path,
        func.count(VisitLog.id).label('count')
    ).group_by(VisitLog.path).order_by(func.count(VisitLog.id).desc()).all()

    return render_template('page_stats.html',
                           stats=stats,
                           title='Статистика по страницам')


@reports_bp.route('/stats/users')
@login_required
def user_stats():
    """Статистика по пользователям"""
    if current_user.role.name != 'admin':
        flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
        return redirect(url_for('index'))

    stats = db.session.query(
        User,
        func.count(VisitLog.id).label('count')
    ).outerjoin(VisitLog, User.id == VisitLog.user_id
                ).group_by(User.id).order_by(func.count(VisitLog.id).desc()).all()

    return render_template('user_stats.html',
                           stats=stats,
                           title='Статистика по пользователям')


@reports_bp.route('/export/pages')
@login_required
def export_page_stats():
    """Экспорт статистики по страницам в CSV"""
    if current_user.role.name != 'admin':
        flash('У вас недостаточно прав для доступа к данной странице.', 'danger')
        return redirect(url_for('index'))

    stats = db.session.query(
        VisitLog.path,
        func.count(VisitLog.id).label('count')
    ).group_by(VisitLog.path).order_by(func.count(VisitLog.id).desc()).all()

    si = StringIO()
    import codecs
    si.write(codecs.BOM_UTF8.decode('utf-8'))

    cw = csv.writer(si, delimiter=',', quoting=csv.QUOTE_MINIMAL)
    cw.writerow(['Страница', 'Количество посещений'])

    for path, count in stats:
        cw.writerow([path, count])

    output = si.getvalue()

    return Response(
        output,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=page_stats.csv'}
    )