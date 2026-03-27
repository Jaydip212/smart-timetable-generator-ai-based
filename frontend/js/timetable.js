/**
 * Timetable Module - Grid rendering, drag & drop
 */

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

let currentTimetableId = null;
let currentEntries = [];
let currentSlots = [];
let dragData = null;

/**
 * Render the timetable grid as an HTML table
 */
function renderTimetableGrid(entries, slots, timetableId) {
    currentTimetableId = timetableId;
    currentEntries = entries;
    currentSlots = slots;

    const container = document.getElementById('timetableGrid');
    if (!container) return;

    // Determine which days are used
    const usedDays = [];
    DAYS.forEach(day => {
        if (entries.some(e => e.day_of_week === day)) usedDays.push(day);
    });
    if (usedDays.length === 0) {
        container.innerHTML = '<div class="empty-state"><div class="empty-state-icon">📅</div><h3>No entries found</h3></div>';
        return;
    }

    // Sort slots
    const sortedSlots = [...slots].sort((a, b) => a.slot_index - b.slot_index);

    // Build entry map
    const entryMap = {};
    entries.forEach(e => {
        if (!entryMap[e.day_of_week]) entryMap[e.day_of_week] = {};
        entryMap[e.day_of_week][e.slot_index] = e;
    });

    // Build table
    const table = document.createElement('table');
    table.className = 'tt-table';

    // Header
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    const timeHeader = document.createElement('th');
    timeHeader.textContent = 'Time';
    headerRow.appendChild(timeHeader);
    usedDays.forEach(day => {
        const th = document.createElement('th');
        th.textContent = day;
        headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    // Body
    const tbody = document.createElement('tbody');

    sortedSlots.forEach(slot => {
        const tr = document.createElement('tr');

        // Time cell
        const timeTd = document.createElement('td');
        timeTd.innerHTML = `<div class="tt-slot-time">${slot.label}</div>`;
        tr.appendChild(timeTd);

        usedDays.forEach(day => {
            const td = document.createElement('td');

            if (slot.is_break) {
                td.innerHTML = `<div class="tt-break">☕ Break</div>`;
                td.style.background = 'rgba(255,184,0,0.05)';
                tr.appendChild(td);
                return;
            }

            const entry = entryMap[day] && entryMap[day][slot.slot_index];

            if (entry && entry.subject && entry.subject.id) {
                const isPractical = entry.subject.is_practical;
                td.setAttribute('draggable', 'true');
                td.className = 'tt-cell';
                td.dataset.day = day;
                td.dataset.slot = slot.slot_index;
                td.dataset.subjectId = entry.subject.id;
                td.dataset.teacherId = entry.teacher ? entry.teacher.id : '';

                td.innerHTML = `
                    <div class="tt-cell">
                        <div class="cell-content ${isPractical ? 'practical' : ''}">
                            <span class="tt-subject-name">${escapeHtml(entry.subject.name)}</span>
                            <span class="tt-teacher-name">👤 ${entry.teacher ? escapeHtml(entry.teacher.name) : '—'}</span>
                            <span class="tt-room">🏫 ${entry.room || '—'}</span>
                        </div>
                    </div>`;

                setupDragEvents(td, day, slot.slot_index, entry);
            } else {
                td.className = 'tt-cell';
                td.dataset.day = day;
                td.dataset.slot = slot.slot_index;
                td.innerHTML = `<div class="tt-free">—</div>`;
                setupDropTarget(td, day, slot.slot_index);
            }

            tr.appendChild(td);
        });

        tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    container.innerHTML = '';
    container.appendChild(table);
}

function setupDragEvents(td, day, slotIndex, entry) {
    td.addEventListener('dragstart', (e) => {
        dragData = { fromDay: day, fromSlot: slotIndex, entry };
        td.style.opacity = '0.5';
        e.dataTransfer.effectAllowed = 'move';
    });

    td.addEventListener('dragend', () => {
        td.style.opacity = '1';
        dragData = null;
    });

    td.addEventListener('dragover', (e) => {
        e.preventDefault();
        td.classList.add('drag-over');
    });

    td.addEventListener('dragleave', () => {
        td.classList.remove('drag-over');
    });

    td.addEventListener('drop', async (e) => {
        e.preventDefault();
        td.classList.remove('drag-over');
        if (dragData && (dragData.fromDay !== day || dragData.fromSlot !== slotIndex)) {
            await swapCells(dragData.fromDay, dragData.fromSlot, day, slotIndex);
        }
    });
}

function setupDropTarget(td, day, slotIndex) {
    td.addEventListener('dragover', (e) => {
        e.preventDefault();
        td.classList.add('drag-over');
    });

    td.addEventListener('dragleave', () => {
        td.classList.remove('drag-over');
    });

    td.addEventListener('drop', async (e) => {
        e.preventDefault();
        td.classList.remove('drag-over');
        if (dragData) {
            await moveCell(dragData.fromDay, dragData.fromSlot, day, slotIndex);
        }
    });
}

async function swapCells(fromDay, fromSlot, toDay, toSlot) {
    try {
        const fromEntry = currentEntries.find(e => e.day_of_week === fromDay && e.slot_index === fromSlot);
        const toEntry = currentEntries.find(e => e.day_of_week === toDay && e.slot_index === toSlot);

        if (!fromEntry) return;

        // Swap: put from's subject into to's slot, and to's subject into from's slot
        await API.updateEntry(currentTimetableId, {
            day_of_week: toDay,
            slot_index: toSlot,
            subject_id: fromEntry.subject ? fromEntry.subject.id : null,
            teacher_id: fromEntry.teacher ? fromEntry.teacher.id : null,
            room: fromEntry.room
        });

        await API.updateEntry(currentTimetableId, {
            day_of_week: fromDay,
            slot_index: fromSlot,
            subject_id: toEntry && toEntry.subject ? toEntry.subject.id : null,
            teacher_id: toEntry && toEntry.teacher ? toEntry.teacher.id : null,
            room: toEntry ? toEntry.room : null
        });

        // Reload
        const result = await API.getTimetable(currentTimetableId);
        currentEntries = result.data.entries;
        renderTimetableGrid(currentEntries, currentSlots, currentTimetableId);
        showToast('Timetable updated!', 'success');
    } catch (err) {
        showToast('Failed to update: ' + err.message, 'error');
    }
}

async function moveCell(fromDay, fromSlot, toDay, toSlot) {
    try {
        const fromEntry = currentEntries.find(e => e.day_of_week === fromDay && e.slot_index === fromSlot);
        if (!fromEntry || !fromEntry.subject) return;

        // Move from -> to, clear from
        await API.updateEntry(currentTimetableId, {
            day_of_week: toDay,
            slot_index: toSlot,
            subject_id: fromEntry.subject.id,
            teacher_id: fromEntry.teacher ? fromEntry.teacher.id : null,
            room: fromEntry.room
        });

        await API.updateEntry(currentTimetableId, {
            day_of_week: fromDay,
            slot_index: fromSlot,
            subject_id: null,
            teacher_id: null,
            room: null
        });

        const result = await API.getTimetable(currentTimetableId);
        currentEntries = result.data.entries;
        renderTimetableGrid(currentEntries, currentSlots, currentTimetableId);
        showToast('Subject moved!', 'success');
    } catch (err) {
        showToast('Failed to move: ' + err.message, 'error');
    }
}

async function detectConflicts() {
    if (!currentTimetableId) return;
    try {
        const result = await API.getConflicts(currentTimetableId);
        const banner = document.getElementById('conflictBanner');
        const countEl = document.getElementById('conflictCount');

        if (result.conflict_count === 0) {
            banner.style.display = 'none';
            showToast('✅ No conflicts found! Timetable is valid.', 'success');
        } else {
            countEl.textContent = result.conflict_count;
            banner.style.display = 'flex';
            showToast(`⚠️ ${result.conflict_count} conflict(s) detected`, 'warning');
        }
    } catch (err) {
        showToast('Error checking conflicts: ' + err.message, 'error');
    }
}

async function exportTimetable(type) {
    if (!currentTimetableId) {
        showToast('No timetable selected', 'error');
        return;
    }
    const url = API.exportUrl(type, currentTimetableId);
    const link = document.createElement('a');
    link.href = url;
    link.download = `timetable_${currentTimetableId}.${type === 'pdf' ? 'pdf' : 'xlsx'}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    showToast(`Export started as ${type.toUpperCase()}`, 'success');
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str || ''));
    return div.innerHTML;
}
