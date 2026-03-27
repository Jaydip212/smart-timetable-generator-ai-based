"""
Smart Timetable Generator - Flask Backend
AI-Based Timetable Generation using CSP (Constraint Satisfaction Problem)
"""

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from models import db
import os

# Import route blueprints
from routes.subjects import subjects_bp
from routes.teachers import teachers_bp
from routes.timetable import timetable_bp
from routes.export import export_bp


def seed_demo_data():
    """Seed demo data if the database is empty (works with SQLite)."""
    from models import TimeSlot, Subject, Teacher, Room, TeacherAvailability

    if TimeSlot.query.count() > 0:
        return  # Already seeded

    print("🌱 Seeding demo data...")

    # --- Time Slots ---
    slots = [
        TimeSlot(slot_index=0, label='08:00 - 09:00', start_time='08:00:00', end_time='09:00:00', is_break=False),
        TimeSlot(slot_index=1, label='09:00 - 10:00', start_time='09:00:00', end_time='10:00:00', is_break=False),
        TimeSlot(slot_index=2, label='10:00 - 10:15', start_time='10:00:00', end_time='10:15:00', is_break=True),
        TimeSlot(slot_index=3, label='10:15 - 11:15', start_time='10:15:00', end_time='11:15:00', is_break=False),
        TimeSlot(slot_index=4, label='11:15 - 12:15', start_time='11:15:00', end_time='12:15:00', is_break=False),
        TimeSlot(slot_index=5, label='12:15 - 13:00', start_time='12:15:00', end_time='13:00:00', is_break=True),
        TimeSlot(slot_index=6, label='13:00 - 14:00', start_time='13:00:00', end_time='14:00:00', is_break=False),
        TimeSlot(slot_index=7, label='14:00 - 15:00', start_time='14:00:00', end_time='15:00:00', is_break=False),
        TimeSlot(slot_index=8, label='15:00 - 16:00', start_time='15:00:00', end_time='16:00:00', is_break=False),
    ]
    db.session.add_all(slots)

    # --- Rooms ---
    rooms = [
        Room(name='Room 101', capacity=60, has_projector=True,  is_lab=False),
        Room(name='Room 102', capacity=60, has_projector=True,  is_lab=False),
        Room(name='Room 201', capacity=60, has_projector=False, is_lab=False),
        Room(name='Lab 301',  capacity=30, has_projector=True,  is_lab=True),
        Room(name='Lab 302',  capacity=30, has_projector=True,  is_lab=True),
    ]
    db.session.add_all(rooms)

    # --- Subjects ---
    s1 = Subject(name='Data Structures',       code='DS101',    credits=4, is_practical=False, hours_per_week=4, duration_slots=1)
    s2 = Subject(name='Database Management',   code='DBMS201',  credits=3, is_practical=False, hours_per_week=3, duration_slots=1)
    s3 = Subject(name='Operating Systems',     code='OS301',    credits=3, is_practical=False, hours_per_week=3, duration_slots=1)
    s4 = Subject(name='Computer Networks',     code='CN401',    credits=3, is_practical=False, hours_per_week=3, duration_slots=1)
    s5 = Subject(name='Software Engineering',  code='SE501',    credits=3, is_practical=False, hours_per_week=3, duration_slots=1)
    s6 = Subject(name='DS Lab',                code='DSL101',   credits=2, is_practical=True,  hours_per_week=2, duration_slots=2)
    s7 = Subject(name='DBMS Lab',              code='DBMSL201', credits=2, is_practical=True,  hours_per_week=2, duration_slots=2)
    s8 = Subject(name='Mathematics',           code='MATH101',  credits=4, is_practical=False, hours_per_week=4, duration_slots=1)
    s9 = Subject(name='Theory of Computation', code='TOC601',   credits=3, is_practical=False, hours_per_week=3, duration_slots=1)
    db.session.add_all([s1, s2, s3, s4, s5, s6, s7, s8, s9])

    # --- Teachers ---
    t1 = Teacher(name='Prof. Rajesh Sharma', email='rajesh@college.edu', department='Computer Science', max_hours_per_week=20)
    t2 = Teacher(name='Prof. Priya Mehta',   email='priya@college.edu',  department='Computer Science', max_hours_per_week=18)
    t3 = Teacher(name='Prof. Suresh Patil',  email='suresh@college.edu', department='Mathematics',       max_hours_per_week=22)
    t4 = Teacher(name='Prof. Anita Desai',   email='anita@college.edu',  department='Computer Science', max_hours_per_week=20)
    t5 = Teacher(name='Prof. Vikram Joshi',  email='vikram@college.edu', department='Computer Science', max_hours_per_week=20)
    db.session.add_all([t1, t2, t3, t4, t5])
    db.session.flush()  # Get IDs

    # --- Teacher-Subject assignments ---
    t1.subjects.extend([s1, s6])    # Rajesh: DS, DS Lab
    t2.subjects.extend([s2, s7])    # Priya:  DBMS, DBMS Lab
    t3.subjects.extend([s8])        # Suresh: Math
    t4.subjects.extend([s3, s5])    # Anita:  OS, SE
    t5.subjects.extend([s4, s9])    # Vikram: CN, TOC

    # --- Teacher Availability (all non-break slots, Mon-Fri) ---
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    teaching_slots = [0, 1, 3, 4, 6, 7, 8]
    for teacher in [t1, t2, t3, t4, t5]:
        for day in days:
            for slot_idx in teaching_slots:
                db.session.add(TeacherAvailability(
                    teacher_id=teacher.id, day_of_week=day,
                    slot_index=slot_idx, is_available=True
                ))

    db.session.commit()
    print("✅ Demo data seeded! (9 subjects, 5 teachers, 9 time slots, 5 rooms)")


def create_app():
    app = Flask(__name__, static_folder='../frontend', static_url_path='')
    app.config.from_object(Config)

    # Enable CORS
    CORS(app, origins=['*'])

    # Initialize DB
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(subjects_bp)
    app.register_blueprint(teachers_bp)
    app.register_blueprint(timetable_bp)
    app.register_blueprint(export_bp)

    # Serve frontend
    @app.route('/')
    def index():
        return send_from_directory('../frontend', 'index.html')

    @app.route('/<path:path>')
    def static_files(path):
        return send_from_directory('../frontend', path)

    # Health check
    @app.route('/api/health')
    def health():
        return jsonify({'status': 'ok', 'message': 'Smart Timetable Generator API is running'})

    # Dashboard stats
    @app.route('/api/dashboard/stats')
    def dashboard_stats():
        from models import Subject, Teacher, Timetable
        return jsonify({
            'success': True,
            'data': {
                'total_subjects':   Subject.query.count(),
                'total_teachers':   Teacher.query.count(),
                'total_timetables': Timetable.query.count(),
                'active_timetables': Timetable.query.filter_by(is_active=True).count(),
            }
        })

    # Analytics: Teacher workload overview
    @app.route('/api/analytics/workload')
    def workload_analytics():
        from models import Teacher, TimetableEntry, Timetable
        teachers = Teacher.query.all()
        active_tts = Timetable.query.filter_by(is_active=True).all()
        active_ids = [t.id for t in active_tts]

        result = []
        for teacher in teachers:
            hours = TimetableEntry.query.filter(
                TimetableEntry.teacher_id == teacher.id,
                TimetableEntry.timetable_id.in_(active_ids),
                TimetableEntry.subject_id.isnot(None)
            ).count() if active_ids else 0
            result.append({
                'teacher_id':   teacher.id,
                'name':         teacher.name,
                'department':   teacher.department,
                'hours_scheduled': hours,
                'max_hours':    teacher.max_hours_per_week,
                'load_pct':     round((hours / teacher.max_hours_per_week * 100), 1) if teacher.max_hours_per_week else 0
            })
        return jsonify({'success': True, 'data': result})

    # Analytics: Subject distribution
    @app.route('/api/analytics/subjects')
    def subject_analytics():
        from models import Subject, TimetableEntry, Timetable
        subjects = Subject.query.all()
        active_tts = Timetable.query.filter_by(is_active=True).all()
        active_ids = [t.id for t in active_tts]

        result = []
        for subject in subjects:
            count = TimetableEntry.query.filter(
                TimetableEntry.subject_id == subject.id,
                TimetableEntry.timetable_id.in_(active_ids)
            ).count() if active_ids else 0
            result.append({
                'subject_id':     subject.id,
                'name':           subject.name,
                'code':           subject.code,
                'hours_scheduled': count,
                'target_hours':   subject.hours_per_week
            })
        return jsonify({'success': True, 'data': result})

    return app


if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
        seed_demo_data()
        print("\n" + "="*50)
        print("  🚀 Smart Timetable Generator Running!")
        print("  🗄️  DB:  SQLite (timetable.db)")
        print("="*50 + "\n")
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)

