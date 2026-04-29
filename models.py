#файл для работы с базой данных
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import re

db = SQLAlchemy()


class Role(db.Model): #роль пользователя
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200))

    # Связь с пользователями
    users = db.relationship('User', back_populates='role')

    def __repr__(self): #для отладки
        return f'<Role {self.name}>'


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    last_name = db.Column(db.String(100))
    first_name = db.Column(db.String(100), nullable=False)
    patronymic = db.Column(db.String(100))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Связь с ролью
    role = db.relationship('Role', back_populates='users')

    @property
    def full_name(self):
        """Возвращает ФИО пользователя"""
        parts = [self.last_name, self.first_name, self.patronymic]
        return ' '.join([p for p in parts if p])

    def __repr__(self): #для отладки
        return f'<User {self.username}>'


class VisitLog(db.Model):
    __tablename__ = 'visit_logs'

    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(200), nullable=False)  # путь страницы
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Связь с пользователем
    user = db.relationship('User', backref='visits')

    def __repr__(self):
        return f'<VisitLog {self.path} at {self.created_at}>'