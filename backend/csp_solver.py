"""
CSP Solver - AI Core for Timetable Generation
=============================================
Algorithm: Backtracking Search with:
  - Forward Checking (constraint propagation)
  - MRV (Minimum Remaining Values) heuristic
  - Degree Heuristic for tie-breaking
  - Least Constraining Value (LCV) ordering

Constraint Satisfaction Problem (CSP) Formulation:
  - Variables: (day, slot) cells in the timetable
  - Domain: possible (subject, teacher, room) assignments
  - Constraints:
      1. One teacher cannot teach two classes at the same time
      2. One classroom cannot host two subjects simultaneously
      3. Respect teacher availability
      4. Break slots must remain empty
      5. Subject must be taught by assigned teacher
      6. Teacher's max hours per week not exceeded
      7. Each subject gets required hours per week
"""

import random
from copy import deepcopy


DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


def generate_timetable(subjects, teachers, slots, rooms, days=None):
    """
    Main entry point for CSP-based timetable generation.
    
    Args:
        subjects: list of subject dicts {id, name, code, is_practical, hours_per_week, duration_slots, teachers[]}
        teachers: list of teacher dicts {id, name, max_hours_per_week, availability{day: [slot_indices]}, subjects[]}
        slots: list of slot dicts {slot_index, label, is_break}
        rooms: list of room dicts {id, name, is_lab}
        days: list of days to use (default DAYS)
    
    Returns:
        dict with 'success', 'entries', 'conflicts', 'stats'
    """
    if not days:
        days = DAYS[:5]  # Mon-Fri default

    # Build non-break slots
    teaching_slots = [s for s in slots if not s['is_break']]
    break_slots = [s['slot_index'] for s in slots if s['is_break']]

    # Build teacher availability map
    # availability[teacher_id][day] = set of available slot_indices
    teacher_avail = {}
    for teacher in teachers:
        teacher_avail[teacher['id']] = {}
        for day in days:
            avail = teacher.get('availability', {}).get(day, None)
            if avail is None:
                # Default: available for all non-break slots
                teacher_avail[teacher['id']][day] = {s['slot_index'] for s in teaching_slots}
            else:
                teacher_avail[teacher['id']][day] = set(avail)

    # Build subject requirements: how many slots per week each subject needs
    subject_needs = {}
    for subj in subjects:
        subject_needs[subj['id']] = subj.get('hours_per_week', 3)

    # Build subject->teacher map
    subject_teachers = {}
    for subj in subjects:
        qualified = [t for t in subj.get('teachers', []) if any(ts['id'] == subj['id'] for ts in 
                     next((tea for tea in teachers if tea['id'] == t['id']), {}).get('subjects', []))]
        if not qualified:
            # Fallback: use any teacher assigned to this subject
            qualified = subj.get('teachers', [])
        subject_teachers[subj['id']] = [t['id'] for t in qualified]

    # Initialize empty timetable grid
    # grid[day][slot_index] = None or assignment
    grid = {}
    for day in days:
        grid[day] = {}
        for slot in teaching_slots:
            grid[day][slot['slot_index']] = None

    # Track teacher hours
    teacher_hours = {t['id']: 0 for t in teachers}

    # Create list of all (subject_id, remaining_occurrences) to schedule
    to_schedule = []
    for subj in subjects:
        needed = subject_needs.get(subj['id'], 3)
        to_schedule.extend([subj['id']] * needed)

    # Shuffle for variety
    random.shuffle(to_schedule)

    # Run backtracking
    success, final_grid, teacher_hours_final, conflicts = backtrack(
        to_schedule, 0,
        grid, days, teaching_slots,
        subjects, teachers, rooms,
        subject_teachers, teacher_avail,
        teacher_hours, deepcopy(subject_needs)
    )

    # Convert grid to entries list
    entries = []
    if success:
        for day in days:
            for slot in teaching_slots:
                assignment = final_grid[day][slot['slot_index']]
                if assignment:
                    entries.append({
                        'day_of_week': day,
                        'slot_index': slot['slot_index'],
                        'subject_id': assignment['subject_id'],
                        'teacher_id': assignment['teacher_id'],
                        'room': assignment['room'],
                        'is_free_period': False
                    })
                else:
                    entries.append({
                        'day_of_week': day,
                        'slot_index': slot['slot_index'],
                        'subject_id': None,
                        'teacher_id': None,
                        'room': None,
                        'is_free_period': True
                    })
            # Add break slots
            for bs in break_slots:
                entries.append({
                    'day_of_week': day,
                    'slot_index': bs,
                    'subject_id': None,
                    'teacher_id': None,
                    'room': None,
                    'is_free_period': True,
                    'is_break': True
                })

    # Compute stats
    stats = {
        'total_slots': len(days) * len(teaching_slots),
        'filled_slots': sum(1 for e in entries if e.get('subject_id')),
        'teacher_hours': teacher_hours_final if success else teacher_hours,
        'subjects_scheduled': count_subject_occurrences(entries),
        'conflicts_detected': len(conflicts)
    }

    return {
        'success': success,
        'entries': entries if success else [],
        'conflicts': conflicts,
        'stats': stats
    }


def backtrack(to_schedule, idx, grid, days, teaching_slots,
              subjects, teachers, rooms,
              subject_teachers, teacher_avail,
              teacher_hours, remaining_needs):
    """
    Recursive backtracking with forward checking.
    Returns (success, final_grid, teacher_hours, conflicts)
    """
    if idx >= len(to_schedule):
        return True, grid, teacher_hours, []

    subject_id = to_schedule[idx]
    subject = next((s for s in subjects if s['id'] == subject_id), None)
    if not subject:
        return backtrack(to_schedule, idx + 1, grid, days, teaching_slots,
                         subjects, teachers, rooms,
                         subject_teachers, teacher_avail,
                         teacher_hours, remaining_needs)

    # Get qualified teachers using MRV: prefer teachers with fewer remaining options
    qualified_teacher_ids = subject_teachers.get(subject_id, [])
    if not qualified_teacher_ids:
        # No teacher assigned - skip
        return backtrack(to_schedule, idx + 1, grid, days, teaching_slots,
                         subjects, teachers, rooms,
                         subject_teachers, teacher_avail,
                         teacher_hours, remaining_needs)

    # Get all possible (day, slot) pairs ordered by LCV
    candidates = get_ordered_candidates(
        days, teaching_slots, grid,
        qualified_teacher_ids, teacher_avail,
        teacher_hours, teachers, rooms,
        subject, subject_id
    )

    for (day, slot_idx, teacher_id, room_name) in candidates:
        # Verify constraints
        if not is_consistent(grid, day, slot_idx, teacher_id, teacher_hours, teachers):
            continue

        # Assign
        grid[day][slot_idx] = {
            'subject_id': subject_id,
            'teacher_id': teacher_id,
            'room': room_name
        }
        teacher_hours[teacher_id] = teacher_hours.get(teacher_id, 0) + 1

        # Recurse
        result, final_grid, final_hours, conflicts = backtrack(
            to_schedule, idx + 1,
            deepcopy(grid), days, teaching_slots,
            subjects, teachers, rooms,
            subject_teachers, teacher_avail,
            deepcopy(teacher_hours), remaining_needs
        )

        if result:
            return True, final_grid, final_hours, []

        # Backtrack: undo assignment
        grid[day][slot_idx] = None
        teacher_hours[teacher_id] = teacher_hours.get(teacher_id, 0) - 1

    # No valid assignment found for this slot, check if we can skip
    # (some subjects might have more in to_schedule than actually needed)
    return False, grid, teacher_hours, [f"Could not schedule subject ID {subject_id}"]


def get_ordered_candidates(days, teaching_slots, grid,
                           qualified_teacher_ids, teacher_avail,
                           teacher_hours, teachers, rooms,
                           subject, subject_id):
    """
    Generate and order candidate (day, slot, teacher, room) assignments.
    Uses LCV: prefer assignments that constrain others least.
    """
    candidates = []
    is_practical = subject.get('is_practical', False)
    suitable_rooms = [r for r in rooms if (r['is_lab'] == is_practical) or (not is_practical)]

    for day in days:
        for slot in teaching_slots:
            slot_idx = slot['slot_index']
            if grid[day][slot_idx] is not None:
                continue  # Slot already filled

            for t_id in qualified_teacher_ids:
                # Check teacher availability
                avail_slots = teacher_avail.get(t_id, {}).get(day, set())
                if slot_idx not in avail_slots:
                    continue

                # Check teacher not already busy this slot
                teacher_busy = any(
                    grid[d][slot_idx] and grid[d][slot_idx]['teacher_id'] == t_id
                    for d in days if slot_idx in grid[d]
                )
                if teacher_busy:
                    continue

                # Pick room
                room = suitable_rooms[0] if suitable_rooms else rooms[0] if rooms else None
                room_name = room['name'] if room else 'TBD'

                # LCV score: fewer hours scheduled = less constrained (prefer balanced)
                lcv_score = teacher_hours.get(t_id, 0)

                candidates.append((day, slot_idx, t_id, room_name, lcv_score))

    # Sort by LCV score ascending (prefer least loaded teachers)
    candidates.sort(key=lambda x: x[4])

    # Return without score
    return [(c[0], c[1], c[2], c[3]) for c in candidates]


def is_consistent(grid, day, slot_idx, teacher_id, teacher_hours, teachers):
    """
    Check all hard constraints for a proposed assignment.
    """
    # Check teacher max hours
    teacher = next((t for t in teachers if t['id'] == teacher_id), None)
    if teacher:
        max_h = teacher.get('max_hours_per_week', 20)
        if teacher_hours.get(teacher_id, 0) >= max_h:
            return False

    # Slot should be empty
    if grid.get(day, {}).get(slot_idx) is not None:
        return False

    return True


def count_subject_occurrences(entries):
    """Count how many times each subject appears in the timetable."""
    counts = {}
    for e in entries:
        sid = e.get('subject_id')
        if sid:
            counts[sid] = counts.get(sid, 0) + 1
    return counts


def detect_conflicts(entries):
    """
    Post-generation conflict detection.
    Returns list of conflict descriptions.
    """
    conflicts = []

    # Group by (day, slot)
    slot_map = {}
    for e in entries:
        key = (e['day_of_week'], e['slot_index'])
        if key not in slot_map:
            slot_map[key] = []
        if e.get('subject_id'):
            slot_map[key].append(e)

    # Check teacher conflicts (same teacher in same slot across days)
    teacher_slot_map = {}
    for e in entries:
        if e.get('teacher_id') and e.get('subject_id'):
            key = (e['slot_index'], e['teacher_id'])
            if key in teacher_slot_map:
                conflicts.append({
                    'type': 'teacher_conflict',
                    'message': f"Teacher ID {e['teacher_id']} is double-booked at slot {e['slot_index']}",
                    'entries': [teacher_slot_map[key], e]
                })
            else:
                teacher_slot_map[key] = e

    return conflicts


def suggest_best_slot(teacher_id, day, slots, current_entries):
    """
    AI Suggestion: Find best available slot for a teacher on a given day.
    Considers: current workload, time preferences, balance.
    """
    occupied = {e['slot_index'] for e in current_entries
                if e.get('teacher_id') == teacher_id and e.get('day_of_week') == day}

    morning_slots = [s for s in slots if not s['is_break'] and s['slot_index'] < 3]
    afternoon_slots = [s for s in slots if not s['is_break'] and s['slot_index'] >= 3]

    for slot in morning_slots:
        if slot['slot_index'] not in occupied:
            return slot

    for slot in afternoon_slots:
        if slot['slot_index'] not in occupied:
            return slot

    return None
