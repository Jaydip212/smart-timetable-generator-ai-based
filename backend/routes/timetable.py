from flask import Blueprint, request, jsonify
from models import db, Timetable, TimetableEntry, Subject, Teacher, TimeSlot, Room
from csp_solver import generate_timetable, detect_conflicts, suggest_best_slot

timetable_bp = Blueprint('timetable', __name__)

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


@timetable_bp.route('/api/timetables', methods=['GET'])
def get_timetables():
    timetables = Timetable.query.order_by(Timetable.created_at.desc()).all()
    return jsonify({'success': True, 'data': [t.to_dict() for t in timetables]})


@timetable_bp.route('/api/timetables/<int:timetable_id>', methods=['GET'])
def get_timetable(timetable_id):
    timetable = Timetable.query.get_or_404(timetable_id)
    entries = TimetableEntry.query.filter_by(timetable_id=timetable_id).all()
    data = timetable.to_dict()
    data['entries'] = [e.to_dict() for e in entries]
    return jsonify({'success': True, 'data': data})


@timetable_bp.route('/api/generate', methods=['POST'])
def generate():
    """Main endpoint: Run AI CSP solver to generate timetable."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400

    name = data.get('name', 'Generated Timetable')
    class_name = data.get('class_name', 'Class A')
    semester = data.get('semester', 'Semester I')
    academic_year = data.get('academic_year', '2025-26')
    subject_ids = data.get('subject_ids', [])
    days_to_use = data.get('days', ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'])

    # Load data from DB
    if subject_ids:
        subjects = Subject.query.filter(Subject.id.in_(subject_ids)).all()
    else:
        subjects = Subject.query.all()

    teachers = Teacher.query.all()
    slots = TimeSlot.query.order_by(TimeSlot.slot_index).all()
    rooms = Room.query.all()

    if not subjects:
        return jsonify({'success': False, 'error': 'No subjects found. Please add subjects first.'}), 400
    if not teachers:
        return jsonify({'success': False, 'error': 'No teachers found. Please add teachers first.'}), 400
    if not slots:
        return jsonify({'success': False, 'error': 'No time slots found.'}), 400

    # Build data structures for CSP solver
    subjects_data = []
    for s in subjects:
        subjects_data.append({
            'id': s.id,
            'name': s.name,
            'code': s.code,
            'is_practical': s.is_practical,
            'hours_per_week': s.hours_per_week,
            'duration_slots': s.duration_slots,
            'teachers': [{'id': t.id, 'name': t.name} for t in s.teachers]
        })

    from models import TeacherAvailability
    teachers_data = []
    for t in teachers:
        avail_records = TeacherAvailability.query.filter_by(teacher_id=t.id).all()
        avail_map = {}
        for a in avail_records:
            if a.is_available:
                if a.day_of_week not in avail_map:
                    avail_map[a.day_of_week] = []
                avail_map[a.day_of_week].append(a.slot_index)
        teachers_data.append({
            'id': t.id,
            'name': t.name,
            'max_hours_per_week': t.max_hours_per_week,
            'subjects': [{'id': s.id, 'name': s.name} for s in t.subjects],
            'availability': avail_map
        })

    slots_data = [s.to_dict() for s in slots]
    rooms_data = [r.to_dict() for r in rooms]

    # Run CSP solver
    result = generate_timetable(
        subjects_data, teachers_data, slots_data, rooms_data,
        days=days_to_use
    )

    if not result['success'] and not result['entries']:
        return jsonify({
            'success': False,
            'error': 'AI solver could not find a valid timetable. Try reducing constraints or adding more teachers.',
            'conflicts': result.get('conflicts', [])
        }), 422

    # Save timetable to DB
    timetable = Timetable(
        name=name,
        class_name=class_name,
        semester=semester,
        academic_year=academic_year
    )
    db.session.add(timetable)
    db.session.flush()

    for entry_data in result['entries']:
        entry = TimetableEntry(
            timetable_id=timetable.id,
            day_of_week=entry_data['day_of_week'],
            slot_index=entry_data['slot_index'],
            subject_id=entry_data.get('subject_id'),
            teacher_id=entry_data.get('teacher_id'),
            room=entry_data.get('room'),
            is_free_period=entry_data.get('is_free_period', True)
        )
        db.session.add(entry)

    db.session.commit()

    response = timetable.to_dict()
    response['entries'] = result['entries']
    response['stats'] = result['stats']
    response['conflicts'] = result.get('conflicts', [])

    return jsonify({'success': True, 'data': response}), 201


@timetable_bp.route('/api/timetables/<int:timetable_id>/entry', methods=['PUT'])
def update_entry(timetable_id):
    """Update a single timetable entry (used for drag-and-drop)."""
    data = request.get_json()
    Timetable.query.get_or_404(timetable_id)

    entry = TimetableEntry.query.filter_by(
        timetable_id=timetable_id,
        day_of_week=data.get('day_of_week'),
        slot_index=data.get('slot_index')
    ).first()

    if not entry:
        entry = TimetableEntry(
            timetable_id=timetable_id,
            day_of_week=data['day_of_week'],
            slot_index=data['slot_index']
        )
        db.session.add(entry)

    entry.subject_id = data.get('subject_id')
    entry.teacher_id = data.get('teacher_id')
    entry.room = data.get('room')
    entry.is_free_period = not bool(data.get('subject_id'))

    db.session.commit()

    # Check conflicts after update
    all_entries = TimetableEntry.query.filter_by(timetable_id=timetable_id).all()
    entries_data = [e.to_dict() for e in all_entries]
    conflicts = detect_conflicts(entries_data)

    return jsonify({
        'success': True,
        'data': entry.to_dict(),
        'conflicts': conflicts
    })


@timetable_bp.route('/api/timetables/<int:timetable_id>/conflicts', methods=['GET'])
def get_conflicts(timetable_id):
    """Detect conflicts in an existing timetable."""
    Timetable.query.get_or_404(timetable_id)
    entries = TimetableEntry.query.filter_by(timetable_id=timetable_id).all()
    entries_data = [e.to_dict() for e in entries]
    conflicts = detect_conflicts(entries_data)
    return jsonify({
        'success': True,
        'conflicts': conflicts,
        'conflict_count': len(conflicts)
    })


@timetable_bp.route('/api/timetables/<int:timetable_id>', methods=['DELETE'])
def delete_timetable(timetable_id):
    timetable = Timetable.query.get_or_404(timetable_id)
    db.session.delete(timetable)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Timetable deleted'})


@timetable_bp.route('/api/suggest-slot', methods=['POST'])
def suggest_slot():
    """AI: Suggest best available slot for a teacher."""
    data = request.get_json()
    teacher_id = data.get('teacher_id')
    day = data.get('day')
    timetable_id = data.get('timetable_id')

    slots = TimeSlot.query.order_by(TimeSlot.slot_index).all()
    slots_data = [s.to_dict() for s in slots]

    current_entries = []
    if timetable_id:
        entries = TimetableEntry.query.filter_by(timetable_id=timetable_id).all()
        current_entries = [e.to_dict() for e in entries]

    suggested = suggest_best_slot(teacher_id, day, slots_data, current_entries)
    return jsonify({'success': True, 'suggestion': suggested})


@timetable_bp.route('/api/slots', methods=['GET'])
def get_slots():
    slots = TimeSlot.query.order_by(TimeSlot.slot_index).all()
    return jsonify({'success': True, 'data': [s.to_dict() for s in slots]})


@timetable_bp.route('/api/rooms', methods=['GET'])
def get_rooms():
    rooms = Room.query.all()
    return jsonify({'success': True, 'data': [r.to_dict() for r in rooms]})
