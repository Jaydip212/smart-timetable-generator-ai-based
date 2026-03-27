from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# M2M: Teacher <-> Subject
teacher_subjects = db.Table(
    'teacher_subjects',
    db.Column('teacher_id', db.Integer, db.ForeignKey('teachers.id'), primary_key=True),
    db.Column('subject_id', db.Integer, db.ForeignKey('subjects.id'), primary_key=True)
)


class TimeSlot(db.Model):
    __tablename__ = 'time_slots'
    id = db.Column(db.Integer, primary_key=True)
    slot_index = db.Column(db.Integer, nullable=False, unique=True)
    label = db.Column(db.String(20), nullable=False)
    start_time = db.Column(db.String(8), nullable=False)   # "HH:MM:SS" - works with SQLite + MySQL
    end_time = db.Column(db.String(8), nullable=False)
    is_break = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'slot_index': self.slot_index,
            'label': self.label,
            'start_time': str(self.start_time),
            'end_time': str(self.end_time),
            'is_break': self.is_break
        }


class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), nullable=False, unique=True)
    credits = db.Column(db.Integer, default=3)
    is_practical = db.Column(db.Boolean, default=False)
    hours_per_week = db.Column(db.Integer, default=3)
    duration_slots = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    teachers = db.relationship('Teacher', secondary=teacher_subjects, back_populates='subjects')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'credits': self.credits,
            'is_practical': self.is_practical,
            'hours_per_week': self.hours_per_week,
            'duration_slots': self.duration_slots,
            'teachers': [{'id': t.id, 'name': t.name} for t in self.teachers]
        }


class Teacher(db.Model):
    __tablename__ = 'teachers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True)
    department = db.Column(db.String(100))
    max_hours_per_week = db.Column(db.Integer, default=20)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    subjects = db.relationship('Subject', secondary=teacher_subjects, back_populates='teachers')
    availability = db.relationship('TeacherAvailability', backref='teacher', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'department': self.department,
            'max_hours_per_week': self.max_hours_per_week,
            'subjects': [{'id': s.id, 'name': s.name, 'code': s.code} for s in self.subjects]
        }


class TeacherAvailability(db.Model):
    __tablename__ = 'teacher_availability'
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False)
    day_of_week = db.Column(db.String(20), nullable=False)  # Mon-Sat, String for SQLite compat
    slot_index = db.Column(db.Integer, nullable=False)
    is_available = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'teacher_id': self.teacher_id,
            'day_of_week': self.day_of_week,
            'slot_index': self.slot_index,
            'is_available': self.is_available
        }


class Room(db.Model):
    __tablename__ = 'rooms'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Integer, default=60)
    has_projector = db.Column(db.Boolean, default=False)
    is_lab = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'capacity': self.capacity,
            'has_projector': self.has_projector,
            'is_lab': self.is_lab
        }


class Timetable(db.Model):
    __tablename__ = 'timetables'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    class_name = db.Column(db.String(100))
    semester = db.Column(db.String(50))
    academic_year = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())

    entries = db.relationship('TimetableEntry', backref='timetable', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'class_name': self.class_name,
            'semester': self.semester,
            'academic_year': self.academic_year,
            'is_active': self.is_active,
            'created_at': str(self.created_at)
        }


class TimetableEntry(db.Model):
    __tablename__ = 'timetable_entries'
    id = db.Column(db.Integer, primary_key=True)
    timetable_id = db.Column(db.Integer, db.ForeignKey('timetables.id'), nullable=False)
    day_of_week = db.Column(db.String(20), nullable=False)  # Mon-Sat, String for SQLite compat
    slot_index = db.Column(db.Integer, nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=True)
    room = db.Column(db.String(50))
    is_free_period = db.Column(db.Boolean, default=False)

    subject = db.relationship('Subject', foreign_keys=[subject_id])
    teacher = db.relationship('Teacher', foreign_keys=[teacher_id])

    def to_dict(self):
        return {
            'id': self.id,
            'timetable_id': self.timetable_id,
            'day_of_week': self.day_of_week,
            'slot_index': self.slot_index,
            'subject': self.subject.to_dict() if self.subject else None,
            'teacher': {'id': self.teacher.id, 'name': self.teacher.name} if self.teacher else None,
            'room': self.room,
            'is_free_period': self.is_free_period
        }
