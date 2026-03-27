from flask import Blueprint, request, jsonify
from models import db, Teacher, Subject, TeacherAvailability

teachers_bp = Blueprint('teachers', __name__)

VALID_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


@teachers_bp.route('/api/teachers', methods=['GET'])
def get_teachers():
    teachers = Teacher.query.all()
    result = []
    for t in teachers:
        t_dict = t.to_dict()
        # Add availability
        avail_records = TeacherAvailability.query.filter_by(teacher_id=t.id).all()
        avail_map = {}
        for a in avail_records:
            if a.day_of_week not in avail_map:
                avail_map[a.day_of_week] = []
            if a.is_available:
                avail_map[a.day_of_week].append(a.slot_index)
        t_dict['availability'] = avail_map
        result.append(t_dict)
    return jsonify({'success': True, 'data': result})


@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['GET'])
def get_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    t_dict = teacher.to_dict()
    avail_records = TeacherAvailability.query.filter_by(teacher_id=teacher_id).all()
    avail_map = {}
    for a in avail_records:
        if a.day_of_week not in avail_map:
            avail_map[a.day_of_week] = []
        if a.is_available:
            avail_map[a.day_of_week].append(a.slot_index)
    t_dict['availability'] = avail_map
    return jsonify({'success': True, 'data': t_dict})


@teachers_bp.route('/api/teachers', methods=['POST'])
def create_teacher():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400

    if 'name' not in data:
        return jsonify({'success': False, 'error': 'Teacher name is required'}), 400

    # Check duplicate email
    if data.get('email'):
        existing = Teacher.query.filter_by(email=data['email']).first()
        if existing:
            return jsonify({'success': False, 'error': 'Email already exists'}), 409

    teacher = Teacher(
        name=data['name'],
        email=data.get('email'),
        department=data.get('department'),
        max_hours_per_week=data.get('max_hours_per_week', 20)
    )

    # Assign subjects
    subject_ids = data.get('subject_ids', [])
    for s_id in subject_ids:
        subject = Subject.query.get(s_id)
        if subject:
            teacher.subjects.append(subject)

    db.session.add(teacher)
    db.session.flush()  # get teacher.id

    # Set availability
    availability = data.get('availability', {})
    for day, slots in availability.items():
        if day in VALID_DAYS:
            for slot_idx in slots:
                avail = TeacherAvailability(
                    teacher_id=teacher.id,
                    day_of_week=day,
                    slot_index=slot_idx,
                    is_available=True
                )
                db.session.add(avail)

    db.session.commit()
    return jsonify({'success': True, 'data': teacher.to_dict()}), 201


@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['PUT'])
def update_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    data = request.get_json()

    if 'name' in data:
        teacher.name = data['name']
    if 'email' in data:
        teacher.email = data['email']
    if 'department' in data:
        teacher.department = data['department']
    if 'max_hours_per_week' in data:
        teacher.max_hours_per_week = data['max_hours_per_week']

    if 'subject_ids' in data:
        teacher.subjects = []
        for s_id in data['subject_ids']:
            subject = Subject.query.get(s_id)
            if subject:
                teacher.subjects.append(subject)

    if 'availability' in data:
        TeacherAvailability.query.filter_by(teacher_id=teacher_id).delete()
        for day, slots in data['availability'].items():
            if day in VALID_DAYS:
                for slot_idx in slots:
                    avail = TeacherAvailability(
                        teacher_id=teacher_id,
                        day_of_week=day,
                        slot_index=slot_idx,
                        is_available=True
                    )
                    db.session.add(avail)

    db.session.commit()
    return jsonify({'success': True, 'data': teacher.to_dict()})


@teachers_bp.route('/api/teachers/<int:teacher_id>', methods=['DELETE'])
def delete_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    db.session.delete(teacher)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Teacher deleted successfully'})


@teachers_bp.route('/api/teachers/<int:teacher_id>/workload', methods=['GET'])
def teacher_workload(teacher_id):
    """Get teacher workload analysis."""
    from models import TimetableEntry, Timetable
    teacher = Teacher.query.get_or_404(teacher_id)

    active_timetables = Timetable.query.filter_by(is_active=True).all()
    workload = {
        'teacher_id': teacher_id,
        'teacher_name': teacher.name,
        'max_hours': teacher.max_hours_per_week,
        'timetables': []
    }

    total_hours = 0
    for tt in active_timetables:
        entries = TimetableEntry.query.filter_by(
            timetable_id=tt.id, teacher_id=teacher_id
        ).all()
        hours = len([e for e in entries if e.subject_id])
        total_hours += hours
        workload['timetables'].append({
            'timetable_id': tt.id,
            'timetable_name': tt.name,
            'hours': hours
        })

    workload['total_hours'] = total_hours
    workload['load_percentage'] = round((total_hours / teacher.max_hours_per_week) * 100, 1) if teacher.max_hours_per_week else 0
    return jsonify({'success': True, 'data': workload})
