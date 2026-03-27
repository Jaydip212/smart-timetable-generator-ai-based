/**
 * Main App Module
 * - SPA Navigation
 * - Subjects CRUD
 * - Teachers CRUD
 * - Generate Timetable
 * - Timetable List/View
 * - Analytics
 * - Toast notifications
 */

// ===================== NAVIGATION =====================

const navItems = document.querySelectorAll('.nav-item');
const sections = document.querySelectorAll('.section');
const pageTitle = document.getElementById('pageTitle');

const sectionTitles = {
    dashboard: 'Dashboard',
    subjects: 'Subjects',
    teachers: 'Teachers',
    generate: 'Generate Timetable',
    timetable: 'Timetables',
    analytics: 'Workload Analysis'
};

function navigateTo(sectionId) {
    // Update nav active state
    navItems.forEach(item => {
        item.classList.remove('active');
        if (item.dataset.section === sectionId) item.classList.add('active');
    });

    // Show section
    sections.forEach(s => {
        s.classList.remove('active');
        if (s.id === `section-${sectionId}`) s.classList.add('active');
    });

    // Update title
    if (pageTitle) pageTitle.textContent = sectionTitles[sectionId] || sectionId;

    // Close mobile sidebar
    closeSidebar();

    // Load data for the section
    switch (sectionId) {
        case 'dashboard': loadDashboard(); break;
        case 'subjects': loadSubjects(); break;
        case 'teachers': loadTeachers(); break;
        case 'generate': loadGenerateSection(); break;
        case 'timetable': loadTimetableList(); break;
        case 'analytics': loadAnalytics(); break;
    }
}

// Attach nav click events
navItems.forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        navigateTo(item.dataset.section);
    });
});

// Sidebar mobile
const sidebar = document.getElementById('sidebar');
const sidebarOverlay = document.getElementById('sidebarOverlay');
const mobileMenuBtn = document.getElementById('mobileMenuBtn');

mobileMenuBtn && mobileMenuBtn.addEventListener('click', () => {
    sidebar.classList.add('open');
    sidebarOverlay.classList.add('open');
});

function closeSidebar() {
    sidebar.classList.remove('open');
    sidebarOverlay && sidebarOverlay.classList.remove('open');
}

// Day chip toggle
document.querySelectorAll('.day-chip').forEach(chip => {
    chip.addEventListener('click', () => {
        chip.classList.toggle('active');
        chip.querySelector('input').checked = chip.classList.contains('active');
    });
});

// ===================== TOAST =====================

function showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
    toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span style="flex:1">${message}</span>`;

    container.appendChild(toast);
    setTimeout(() => {
        toast.style.animation = 'slideOutRight 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

const style = document.createElement('style');
style.textContent = `@keyframes slideOutRight { to { transform: translateX(110%); opacity: 0; } }`;
document.head.appendChild(style);

// ===================== DASHBOARD =====================

async function loadDashboard() {
    try {
        const result = await API.getDashboardStats();
        const d = result.data;

        animateCount('stat-subjects-count', d.total_subjects);
        animateCount('stat-teachers-count', d.total_teachers);
        animateCount('stat-timetables-count', d.total_timetables);
        animateCount('stat-active-count', d.active_timetables);

        // Check connection
        document.getElementById('connectionStatus').innerHTML =
            `<div class="status-dot"></div><span>Connected</span>`;
    } catch (err) {
        document.getElementById('connectionStatus').innerHTML =
            `<div class="status-dot" style="background:var(--danger)"></div><span>Offline</span>`;
        showToast('Backend not connected. Start Flask server first.', 'error', 6000);
    }
}

function animateCount(elId, target) {
    const el = document.getElementById(elId);
    if (!el) return;
    let start = 0;
    const step = Math.ceil(target / 20);
    const interval = setInterval(() => {
        start = Math.min(start + step, target);
        el.textContent = start;
        if (start >= target) clearInterval(interval);
    }, 50);
}

// ===================== SUBJECTS =====================

let subjectsData = [];

async function loadSubjects() {
    try {
        const result = await API.getSubjects();
        subjectsData = result.data || [];
        renderSubjectsTable(subjectsData);
    } catch (err) {
        showToast('Failed to load subjects: ' + err.message, 'error');
    }
}

function renderSubjectsTable(subjects) {
    const tbody = document.getElementById('subjectsTableBody');
    if (!tbody) return;

    if (!subjects.length) {
        tbody.innerHTML = `
            <tr><td colspan="8">
                <div class="empty-state">
                    <div class="empty-state-icon">📚</div>
                    <h3>No subjects yet</h3>
                    <p>Add your first subject to get started</p>
                    <button class="btn btn-primary" onclick="openSubjectModal()">Add Subject</button>
                </div>
            </td></tr>`;
        return;
    }

    tbody.innerHTML = subjects.map((s, i) => `
        <tr>
            <td style="color:var(--text-muted)">${i + 1}</td>
            <td style="color:var(--text-primary);font-weight:500">${escapeHtml(s.name)}</td>
            <td><span class="badge badge-theory">${escapeHtml(s.code)}</span></td>
            <td>${s.credits}</td>
            <td><span class="badge ${s.is_practical ? 'badge-practical' : 'badge-theory'}">${s.is_practical ? 'Practical' : 'Theory'}</span></td>
            <td>${s.hours_per_week} hrs</td>
            <td style="font-size:12px;color:var(--text-muted)">
                ${(s.teachers || []).map(t => `<span class="subject-tag">${escapeHtml(t.name)}</span>`).join(' ') || '—'}
            </td>
            <td>
                <div style="display:flex;gap:6px">
                    <button class="btn btn-ghost btn-sm" onclick="editSubject(${s.id})">✏️</button>
                    <button class="btn btn-danger btn-sm" onclick="deleteSubject(${s.id})">🗑️</button>
                </div>
            </td>
        </tr>`).join('');
}

function filterSubjects(query) {
    const filtered = subjectsData.filter(s =>
        s.name.toLowerCase().includes(query.toLowerCase()) ||
        s.code.toLowerCase().includes(query.toLowerCase())
    );
    renderSubjectsTable(filtered);
}

// Subject Modal
function openSubjectModal(subject = null) {
    const modal = document.getElementById('subjectModal');
    const title = document.getElementById('subjectModalTitle');

    document.getElementById('subjectId').value = subject ? subject.id : '';
    document.getElementById('subjectName').value = subject ? subject.name : '';
    document.getElementById('subjectCode').value = subject ? subject.code : '';
    document.getElementById('subjectCredits').value = subject ? subject.credits : 3;
    document.getElementById('subjectHours').value = subject ? subject.hours_per_week : 3;
    document.getElementById('subjectType').value = subject ? String(subject.is_practical) : 'false';
    title.textContent = subject ? 'Edit Subject' : 'Add Subject';

    // Load teacher chips
    loadTeacherChips(subject ? subject.teachers.map(t => t.id) : []);

    modal.classList.add('open');
}

function closeSubjectModal() {
    document.getElementById('subjectModal').classList.remove('open');
}

async function loadTeacherChips(selectedIds = []) {
    const container = document.getElementById('teacherChips');
    try {
        const result = await API.getTeachers();
        const teachers = result.data || [];
        container.innerHTML = teachers.map(t => `
            <div class="chip ${selectedIds.includes(t.id) ? 'selected' : ''}"
                 data-id="${t.id}" onclick="toggleChip(this)">
                ${escapeHtml(t.name)}
            </div>`).join('');
    } catch (err) {
        container.innerHTML = '<span style="color:var(--text-muted);font-size:12px">Load teachers first</span>';
    }
}

function toggleChip(el) {
    el.classList.toggle('selected');
}

async function saveSubject() {
    const id = document.getElementById('subjectId').value;
    const name = document.getElementById('subjectName').value.trim();
    const code = document.getElementById('subjectCode').value.trim();

    if (!name || !code) {
        showToast('Subject name and code are required', 'error');
        return;
    }

    const selectedTeacherIds = Array.from(document.querySelectorAll('#teacherChips .chip.selected'))
        .map(c => parseInt(c.dataset.id));

    const data = {
        name,
        code,
        credits: parseInt(document.getElementById('subjectCredits').value),
        hours_per_week: parseInt(document.getElementById('subjectHours').value),
        is_practical: document.getElementById('subjectType').value === 'true',
        teacher_ids: selectedTeacherIds
    };

    try {
        if (id) {
            await API.updateSubject(id, data);
            showToast('Subject updated successfully!', 'success');
        } else {
            await API.createSubject(data);
            showToast('Subject added successfully!', 'success');
        }
        closeSubjectModal();
        loadSubjects();
    } catch (err) {
        showToast('Error: ' + err.message, 'error');
    }
}

async function editSubject(id) {
    const subject = subjectsData.find(s => s.id === id);
    if (subject) openSubjectModal(subject);
}

async function deleteSubject(id) {
    if (!confirm('Are you sure you want to delete this subject?')) return;
    try {
        await API.deleteSubject(id);
        showToast('Subject deleted', 'success');
        loadSubjects();
    } catch (err) {
        showToast('Error: ' + err.message, 'error');
    }
}

// ===================== TEACHERS =====================

let teachersData = [];

async function loadTeachers() {
    try {
        const result = await API.getTeachers();
        teachersData = result.data || [];
        renderTeachersGrid(teachersData);
    } catch (err) {
        showToast('Failed to load teachers: ' + err.message, 'error');
    }
}

function renderTeachersGrid(teachers) {
    const grid = document.getElementById('teachersGrid');
    if (!grid) return;

    if (!teachers.length) {
        grid.innerHTML = `
            <div class="empty-state" style="grid-column:1/-1">
                <div class="empty-state-icon">👨‍🏫</div>
                <h3>No teachers yet</h3>
                <p>Add your first teacher to get started</p>
                <button class="btn btn-primary" onclick="openTeacherModal()">Add Teacher</button>
            </div>`;
        return;
    }

    grid.innerHTML = teachers.map(t => {
        const initials = t.name.split(' ').filter(w => w.match(/^[A-Z]/)).map(w => w[0]).join('').slice(0, 2).toUpperCase() || t.name.slice(0, 2).toUpperCase();
        return `
        <div class="teacher-card">
            <div class="teacher-card-header">
                <div class="teacher-avatar">${initials}</div>
                <div>
                    <div class="teacher-name">${escapeHtml(t.name)}</div>
                    <div class="teacher-dept">${escapeHtml(t.department || t.email || 'No department')}</div>
                </div>
            </div>
            <div class="teacher-subjects">
                ${(t.subjects || []).slice(0, 4).map(s => `<span class="subject-tag">${escapeHtml(s.code)}</span>`).join('')}
                ${(t.subjects || []).length > 4 ? `<span class="subject-tag">+${t.subjects.length - 4}</span>` : ''}
                ${(t.subjects || []).length === 0 ? '<span style="color:var(--text-muted);font-size:12px">No subjects assigned</span>' : ''}
            </div>
            <div class="teacher-card-footer">
                <div class="hours-info">Max: <span>${t.max_hours_per_week}</span> hrs/week</div>
                <div class="teacher-actions">
                    <button class="btn btn-ghost btn-sm" onclick="editTeacher(${t.id})">✏️ Edit</button>
                    <button class="btn btn-danger btn-sm" onclick="deleteTeacher(${t.id})">🗑️</button>
                </div>
            </div>
        </div>`;
    }).join('');
}

// Teacher Modal
let slotsData = [];
const TEACHER_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

async function openTeacherModal(teacher = null) {
    const modal = document.getElementById('teacherModal');
    const title = document.getElementById('teacherModalTitle');

    document.getElementById('teacherId').value = teacher ? teacher.id : '';
    document.getElementById('teacherName').value = teacher ? teacher.name : '';
    document.getElementById('teacherEmail').value = teacher ? (teacher.email || '') : '';
    document.getElementById('teacherDept').value = teacher ? (teacher.department || '') : '';
    document.getElementById('teacherMaxHours').value = teacher ? teacher.max_hours_per_week : 20;
    title.textContent = teacher ? 'Edit Teacher' : 'Add Teacher';

    // Load subject chips
    loadSubjectChips(teacher ? teacher.subjects.map(s => s.id) : []);

    // Load slots for availability grid
    try {
        const slotsResult = await API.getSlots();
        slotsData = slotsResult.data || [];
    } catch (e) {
        slotsData = [];
    }

    renderAvailabilityGrid(teacher ? teacher.availability : {});

    modal.classList.add('open');
}

function closeTeacherModal() {
    document.getElementById('teacherModal').classList.remove('open');
}

async function loadSubjectChips(selectedIds = []) {
    const container = document.getElementById('subjectChips');
    try {
        const result = await API.getSubjects();
        const subjects = result.data || [];
        container.innerHTML = subjects.map(s => `
            <div class="chip ${selectedIds.includes(s.id) ? 'selected' : ''}"
                 data-id="${s.id}" onclick="toggleChip(this)">
                ${escapeHtml(s.code)}: ${escapeHtml(s.name)}
            </div>`).join('');
    } catch (err) {
        container.innerHTML = '<span style="color:var(--text-muted);font-size:12px">Load subjects first</span>';
    }
}

function renderAvailabilityGrid(currentAvail = {}) {
    const grid = document.getElementById('availabilityGrid');
    if (!grid) return;

    const teachingSlots = slotsData.filter(s => !s.is_break).sort((a, b) => a.slot_index - b.slot_index);
    const colCount = 1 + teachingSlots.length;

    // Build grid-template-columns
    const colTemplate = `120px repeat(${teachingSlots.length}, 1fr)`;
    grid.style.display = 'grid';

    // Header row
    const headerRow = document.createElement('div');
    headerRow.className = 'avail-header-row';
    headerRow.style.gridTemplateColumns = colTemplate;
    headerRow.style.display = 'grid';
    headerRow.innerHTML = `<div class="avail-day-cell">Day / Slot</div>` +
        teachingSlots.map(s => `<div class="avail-slot" style="font-weight:600;color:var(--text-secondary);font-size:9px;background:var(--bg-elevated)">${s.label}</div>`).join('');

    grid.innerHTML = '';
    grid.appendChild(headerRow);

    TEACHER_DAYS.forEach(day => {
        const row = document.createElement('div');
        row.className = 'avail-row';
        row.style.gridTemplateColumns = colTemplate;
        row.style.display = 'grid';
        row.style.borderBottom = '1px solid var(--border)';

        const dayCell = document.createElement('div');
        dayCell.className = 'avail-day-cell';
        dayCell.textContent = day.slice(0, 3);
        row.appendChild(dayCell);

        teachingSlots.forEach(slot => {
            const isAvail = currentAvail[day] && currentAvail[day].includes(slot.slot_index);
            const slotDiv = document.createElement('div');
            slotDiv.className = `avail-slot ${isAvail ? 'available' : ''}`;
            slotDiv.textContent = isAvail ? '✓' : '·';
            slotDiv.dataset.day = day;
            slotDiv.dataset.slot = slot.slot_index;

            slotDiv.addEventListener('click', () => {
                slotDiv.classList.toggle('available');
                slotDiv.textContent = slotDiv.classList.contains('available') ? '✓' : '·';
            });

            row.appendChild(slotDiv);
        });

        grid.appendChild(row);
    });
}

async function saveTeacher() {
    const id = document.getElementById('teacherId').value;
    const name = document.getElementById('teacherName').value.trim();

    if (!name) {
        showToast('Teacher name is required', 'error');
        return;
    }

    const selectedSubjectIds = Array.from(document.querySelectorAll('#subjectChips .chip.selected'))
        .map(c => parseInt(c.dataset.id));

    // Gather availability
    const availability = {};
    document.querySelectorAll('.avail-slot.available').forEach(slot => {
        const day = slot.dataset.day;
        const slotIdx = parseInt(slot.dataset.slot);
        if (day && !isNaN(slotIdx)) {
            if (!availability[day]) availability[day] = [];
            availability[day].push(slotIdx);
        }
    });

    const data = {
        name,
        email: document.getElementById('teacherEmail').value.trim() || null,
        department: document.getElementById('teacherDept').value.trim() || null,
        max_hours_per_week: parseInt(document.getElementById('teacherMaxHours').value),
        subject_ids: selectedSubjectIds,
        availability
    };

    try {
        if (id) {
            await API.updateTeacher(id, data);
            showToast('Teacher updated successfully!', 'success');
        } else {
            await API.createTeacher(data);
            showToast('Teacher added successfully!', 'success');
        }
        closeTeacherModal();
        loadTeachers();
    } catch (err) {
        showToast('Error: ' + err.message, 'error');
    }
}

async function editTeacher(id) {
    const teacher = teachersData.find(t => t.id === id);
    if (teacher) openTeacherModal(teacher);
}

async function deleteTeacher(id) {
    if (!confirm('Are you sure you want to delete this teacher?')) return;
    try {
        await API.deleteTeacher(id);
        showToast('Teacher deleted', 'success');
        loadTeachers();
    } catch (err) {
        showToast('Error: ' + err.message, 'error');
    }
}

// ===================== GENERATE =====================

let allSubjectsForGen = [];

async function loadGenerateSection() {
    try {
        const result = await API.getSubjects();
        allSubjectsForGen = result.data || [];
        renderSubjectsPicker(allSubjectsForGen);
    } catch (err) {
        showToast('Failed to load subjects: ' + err.message, 'error');
    }
}

function renderSubjectsPicker(subjects) {
    const picker = document.getElementById('subjectsPicker');
    if (!picker) return;

    if (!subjects.length) {
        picker.innerHTML = `<div style="color:var(--text-muted);font-size:13px;padding:12px">No subjects found. <a href="#" onclick="navigateTo('subjects')" style="color:var(--primary)">Add subjects first</a></div>`;
        return;
    }

    picker.innerHTML = subjects.map(s => `
        <label class="subject-picker-item selected" data-id="${s.id}">
            <input type="checkbox" value="${s.id}" checked>
            <span>${escapeHtml(s.code)}</span>
            <span style="font-size:11px;color:var(--text-muted)">${escapeHtml(s.name)}</span>
        </label>`).join('');

    picker.querySelectorAll('.subject-picker-item').forEach(item => {
        item.addEventListener('click', () => {
            item.classList.toggle('selected');
            item.querySelector('input').checked = item.classList.contains('selected');
        });
    });
}

function selectAllSubjects() {
    document.querySelectorAll('.subject-picker-item').forEach(item => {
        item.classList.add('selected');
        item.querySelector('input').checked = true;
    });
}

function clearAllSubjects() {
    document.querySelectorAll('.subject-picker-item').forEach(item => {
        item.classList.remove('selected');
        item.querySelector('input').checked = false;
    });
}

async function runGenerate() {
    const btn = document.getElementById('generateBtn');
    const name = document.getElementById('genName').value.trim();

    if (!name) {
        showToast('Please enter a timetable name', 'error');
        document.getElementById('genName').focus();
        return;
    }

    const days = Array.from(document.querySelectorAll('.day-chip.active input'))
        .map(i => i.value);

    if (!days.length) {
        showToast('Please select at least one day', 'error');
        return;
    }

    const selectedSubjectIds = Array.from(document.querySelectorAll('.subject-picker-item.selected input'))
        .map(i => parseInt(i.value));

    if (!selectedSubjectIds.length) {
        showToast('Please select at least one subject', 'error');
        return;
    }

    // Show loading
    btn.classList.add('loading');
    btn.disabled = true;

    // Animate algo steps
    animateAlgoSteps();

    try {
        const result = await API.generateTimetable({
            name,
            class_name: document.getElementById('genClass').value,
            semester: document.getElementById('genSemester').value,
            academic_year: document.getElementById('genYear').value,
            days,
            subject_ids: selectedSubjectIds
        });

        if (result.success) {
            const stats = result.data.stats;
            showToast(`✅ Timetable generated! ${stats.filled_slots} slots filled.`, 'success', 5000);

            // Navigate to timetable view
            setTimeout(() => {
                navigateTo('timetable');
                openTimetable(result.data.id);
            }, 800);
        }
    } catch (err) {
        showToast('Generation failed: ' + err.message, 'error');
    } finally {
        btn.classList.remove('loading');
        btn.disabled = false;
        resetAlgoSteps();
    }
}

function animateAlgoSteps() {
    const steps = [1, 2, 3, 4];
    steps.forEach((n, i) => {
        setTimeout(() => {
            const el = document.getElementById(`algo-step-${n}`);
            if (el) {
                el.classList.add('active');
                if (i > 0) {
                    const prev = document.getElementById(`algo-step-${steps[i - 1]}`);
                    if (prev) { prev.classList.remove('active'); prev.classList.add('done'); }
                }
            }
        }, i * 600);
    });
}

function resetAlgoSteps() {
    [1, 2, 3, 4].forEach(n => {
        const el = document.getElementById(`algo-step-${n}`);
        if (el) { el.classList.remove('active', 'done'); }
    });
}

// ===================== TIMETABLE LIST =====================

let allTimetables = [];

async function loadTimetableList() {
    showTimetableList();
    const listEl = document.getElementById('timetableList');

    try {
        const result = await API.getTimetables();
        allTimetables = result.data || [];

        if (!allTimetables.length) {
            listEl.innerHTML = `
                <div class="empty-state" style="grid-column:1/-1">
                    <div class="empty-state-icon">📅</div>
                    <h3>No timetables yet</h3>
                    <p>Generate your first AI-powered timetable</p>
                    <button class="btn btn-primary" onclick="navigateTo('generate')">⚡ Generate Now</button>
                </div>`;
            return;
        }

        listEl.innerHTML = allTimetables.map(tt => `
            <div class="timetable-item-card" onclick="openTimetable(${tt.id})">
                <div class="timetable-item-name">${escapeHtml(tt.name)}</div>
                <div class="timetable-item-meta">
                    <span>📚 ${escapeHtml(tt.class_name || '—')}</span>
                    <span>📋 ${escapeHtml(tt.semester || '—')}</span>
                    <span>📆 ${escapeHtml(tt.academic_year || '—')}</span>
                    <span>🕐 ${new Date(tt.created_at).toLocaleDateString('en-IN')}</span>
                </div>
                <div class="timetable-item-actions" onclick="event.stopPropagation()">
                    <button class="btn btn-primary btn-sm" onclick="openTimetable(${tt.id})">👁 View</button>
                    <button class="btn btn-secondary btn-sm" onclick="exportTimetable_list('pdf', ${tt.id})">📄 PDF</button>
                    <button class="btn btn-secondary btn-sm" onclick="exportTimetable_list('excel', ${tt.id})">📊 Excel</button>
                    <button class="btn btn-danger btn-sm" onclick="deleteTimetableItem(${tt.id})">🗑️</button>
                </div>
            </div>`).join('');
    } catch (err) {
        showToast('Failed to load timetables: ' + err.message, 'error');
    }
}

function exportTimetable_list(type, id) {
    const url = API.exportUrl(type, id);
    const link = document.createElement('a');
    link.href = url;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    showToast(`Exporting as ${type.toUpperCase()}...`, 'info');
}

async function deleteTimetableItem(id) {
    if (!confirm('Delete this timetable?')) return;
    try {
        await API.deleteTimetable(id);
        showToast('Timetable deleted', 'success');
        loadTimetableList();
    } catch (err) {
        showToast('Error: ' + err.message, 'error');
    }
}

async function openTimetable(id) {
    document.getElementById('timetableListView').style.display = 'none';
    document.getElementById('timetableDetailView').style.display = 'block';

    currentTimetableId = id;

    try {
        const [ttResult, slotsResult] = await Promise.all([
            API.getTimetable(id),
            API.getSlots()
        ]);

        const tt = ttResult.data;
        const slots = slotsResult.data || [];

        document.getElementById('timetableMeta').innerHTML = `
            <h2>${escapeHtml(tt.name)}</h2>
            <p>${escapeHtml(tt.class_name || '')} ${tt.semester ? '| ' + tt.semester : ''} ${tt.academic_year ? '| ' + tt.academic_year : ''}</p>`;

        renderTimetableGrid(tt.entries, slots, id);
    } catch (err) {
        showToast('Failed to load timetable: ' + err.message, 'error');
    }
}

function showTimetableList() {
    document.getElementById('timetableListView').style.display = 'block';
    document.getElementById('timetableDetailView').style.display = 'none';
    document.getElementById('conflictBanner').style.display = 'none';
}

// ===================== ANALYTICS =====================

async function loadAnalytics() {
    const grid = document.getElementById('analyticsGrid');
    grid.innerHTML = `<div class="loading-card"><div class="spinner"></div><span>Loading analytics...</span></div>`;

    try {
        const [workloadResult, subjectResult] = await Promise.all([
            API.getWorkloadAnalytics(),
            API.getSubjectAnalytics()
        ]);

        const workload = workloadResult.data || [];
        const subjects = subjectResult.data || [];

        grid.innerHTML = `
            <div class="analytics-section">
                <h2>👨‍🏫 Teacher Workload Distribution</h2>
                ${workload.length === 0 ? '<p class="text-muted" style="text-align:center;padding:20px">No data yet. Generate a timetable first.</p>' :
                    workload.map(t => {
                        const pct = Math.min(t.load_pct, 100);
                        const cls = pct < 50 ? 'low' : pct < 80 ? 'medium' : 'high';
                        return `
                        <div class="workload-item">
                            <div class="workload-header">
                                <span class="workload-name">${escapeHtml(t.name)} <span style="color:var(--text-muted);font-size:12px">(${escapeHtml(t.department || 'N/A')})</span></span>
                                <span class="workload-hours">${t.hours_scheduled}/${t.max_hours} hrs (${t.load_pct}%)</span>
                            </div>
                            <div class="workload-bar-track">
                                <div class="workload-bar-fill ${cls}" style="width:${pct}%"></div>
                            </div>
                        </div>`;
                    }).join('')}
            </div>

            <div class="analytics-section">
                <h2>📚 Subject Scheduling Status</h2>
                ${subjects.length === 0 ? '<p class="text-muted" style="text-align:center;padding:20px">No subjects found.</p>' :
                    `<div style="overflow-x:auto">
                    <table class="data-table">
                        <thead>
                            <tr>
                                <th>Subject</th>
                                <th>Code</th>
                                <th>Scheduled</th>
                                <th>Target</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${subjects.map(s => {
                                const pct = s.target_hours > 0 ? Math.round((s.hours_scheduled / s.target_hours) * 100) : 0;
                                const status = pct >= 100 ? '✅ Complete' : pct > 0 ? '🟡 Partial' : '⭕ Not scheduled';
                                return `<tr>
                                    <td style="color:var(--text-primary)">${escapeHtml(s.name)}</td>
                                    <td><span class="badge badge-theory">${escapeHtml(s.code)}</span></td>
                                    <td>${s.hours_scheduled} hrs</td>
                                    <td>${s.target_hours} hrs</td>
                                    <td>${status}</td>
                                </tr>`;
                            }).join('')}
                        </tbody>
                    </table></div>`}
            </div>`;
    } catch (err) {
        grid.innerHTML = `<div class="empty-state"><div class="empty-state-icon">📊</div><h3>Failed to load</h3><p>${err.message}</p></div>`;
    }
}

// ===================== INIT =====================

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});

// Expose to HTML
window.navigateTo = navigateTo;
window.openSubjectModal = openSubjectModal;
window.closeSubjectModal = closeSubjectModal;
window.saveSubject = saveSubject;
window.editSubject = editSubject;
window.deleteSubject = deleteSubject;
window.filterSubjects = filterSubjects;
window.openTeacherModal = openTeacherModal;
window.closeTeacherModal = closeTeacherModal;
window.saveTeacher = saveTeacher;
window.editTeacher = editTeacher;
window.deleteTeacher = deleteTeacher;
window.toggleChip = toggleChip;
window.selectAllSubjects = selectAllSubjects;
window.clearAllSubjects = clearAllSubjects;
window.runGenerate = runGenerate;
window.openTimetable = openTimetable;
window.showTimetableList = showTimetableList;
window.deleteTimetableItem = deleteTimetableItem;
window.exportTimetable_list = exportTimetable_list;
window.detectConflicts = detectConflicts;
window.exportTimetable = exportTimetable;
window.loadAnalytics = loadAnalytics;
window.showToast = showToast;
window.closeSidebar = closeSidebar;
