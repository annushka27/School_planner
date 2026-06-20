from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    study_streak = db.Column(db.Integer, default=0)
    last_activity_date = db.Column(db.Date, nullable=True)
    avatar = db.Column(db.String(300), default='https://api.dicebear.com/7.x/adventurer/svg?seed=student')

    # Relationships
    subjects = db.relationship('Subject', backref='user', lazy=True, cascade="all, delete-orphan")
    tasks = db.relationship('Task', backref='user', lazy=True, cascade="all, delete-orphan")
    timetable_entries = db.relationship('Timetable', backref='user', lazy=True, cascade="all, delete-orphan")
    goals = db.relationship('Goal', backref='user', lazy=True, cascade="all, delete-orphan")
    exams = db.relationship('Exam', backref='user', lazy=True, cascade="all, delete-orphan")

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_name = db.Column(db.String(100), nullable=False)
    color = db.Column(db.String(7), default='#3b82f6') # Default nice blue hex

    # Relationships
    tasks = db.relationship('Task', backref='subject', lazy=True, cascade="all, delete-orphan")
    timetable_entries = db.relationship('Timetable', backref='subject', lazy=True, cascade="all, delete-orphan")
    exams = db.relationship('Exam', backref='subject', lazy=True, cascade="all, delete-orphan")

class Task(db.Model):
    __tablename__ = 'tasks'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=True)
    task_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    priority = db.Column(db.String(20), default='Medium') # High, Medium, Low
    deadline = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='Pending') # Pending, Completed
    completed_at = db.Column(db.DateTime, nullable=True)

class Timetable(db.Model):
    __tablename__ = 'timetable'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    day = db.Column(db.String(15), nullable=False) # Monday, Tuesday, etc.
    start_time = db.Column(db.String(5), nullable=False) # HH:MM format (24h)
    end_time = db.Column(db.String(5), nullable=False) # HH:MM format (24h)

class Goal(db.Model):
    __tablename__ = 'goals'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default='Pending') # Pending, Completed
    target_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Exam(db.Model):
    __tablename__ = 'exams'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    exam_name = db.Column(db.String(200), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
