from flask import Blueprint, request, jsonify
from models import db, Subject, Teacher, teacher_subjects

subjects_bp = Blueprint('subjects', __name__)


@subjects_bp.route('/api/subjects', methods=['GET'])
def get_subjects():
    subjects = Subject.query.all()
    return jsonify({'success': True, 'data': [s.to_dict() for s in subjects]})


@subjects_bp.route('/api/subjects/<int:subject_id>', methods=['GET'])
def get_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    return jsonify({'success': True, 'data': subject.to_dict()})


@subjects_bp.route('/api/subjects', methods=['POST'])
def create_subject():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400

    required = ['name', 'code']
    for field in required:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400

    # Check duplicate code
    existing = Subject.query.filter_by(code=data['code']).first()
    if existing:
        return jsonify({'success': False, 'error': 'Subject code already exists'}), 409

    subject = Subject(
        name=data['name'],
        code=data['code'],
        credits=data.get('credits', 3),
        is_practical=data.get('is_practical', False),
        hours_per_week=data.get('hours_per_week', 3),
        duration_slots=data.get('duration_slots', 1)
    )

    # Assign teachers
    teacher_ids = data.get('teacher_ids', [])
    for t_id in teacher_ids:
        teacher = Teacher.query.get(t_id)
        if teacher:
            subject.teachers.append(teacher)

    db.session.add(subject)
    db.session.commit()
    return jsonify({'success': True, 'data': subject.to_dict()}), 201


@subjects_bp.route('/api/subjects/<int:subject_id>', methods=['PUT'])
def update_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    data = request.get_json()

    if 'name' in data:
        subject.name = data['name']
    if 'code' in data:
        subject.code = data['code']
    if 'credits' in data:
        subject.credits = data['credits']
    if 'is_practical' in data:
        subject.is_practical = data['is_practical']
    if 'hours_per_week' in data:
        subject.hours_per_week = data['hours_per_week']
    if 'duration_slots' in data:
        subject.duration_slots = data['duration_slots']

    # Update teacher assignments
    if 'teacher_ids' in data:
        subject.teachers = []
        for t_id in data['teacher_ids']:
            teacher = Teacher.query.get(t_id)
            if teacher:
                subject.teachers.append(teacher)

    db.session.commit()
    return jsonify({'success': True, 'data': subject.to_dict()})


@subjects_bp.route('/api/subjects/<int:subject_id>', methods=['DELETE'])
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    db.session.delete(subject)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Subject deleted successfully'})
