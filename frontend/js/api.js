/**
 * API Module - All backend calls
 * Auto-detects Vercel (same domain) vs localhost:5000
 */

// If running on Vercel or any non-localhost domain → use same origin (/api)
// If running locally via file:// or localhost:5500 → use localhost:5000
const isLocalhost = window.location.hostname === 'localhost' ||
                    window.location.hostname === '127.0.0.1' ||
                    window.location.protocol === 'file:';

// When served by Flask directly (localhost:5000 or Vercel), use relative /api
// When opened via Live Server (localhost:5500), use full localhost:5000
const API_BASE = (isLocalhost && window.location.port === '5500')
    ? 'http://localhost:5000/api'
    : '/api';


async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };
    if (body) options.body = JSON.stringify(body);

    try {
        const res = await fetch(API_BASE + endpoint, options);
        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.error || `Server error: ${res.status}`);
        }
        return data;
    } catch (err) {
        if (err.name === 'TypeError') {
            throw new Error('Cannot connect to backend. Make sure the Flask server is running on port 5000.');
        }
        throw err;
    }
}

// Dashboard
const API = {
    // Dashboard stats
    getDashboardStats: () => apiCall('/dashboard/stats'),

    // Subjects
    getSubjects: () => apiCall('/subjects'),
    createSubject: (data) => apiCall('/subjects', 'POST', data),
    updateSubject: (id, data) => apiCall(`/subjects/${id}`, 'PUT', data),
    deleteSubject: (id) => apiCall(`/subjects/${id}`, 'DELETE'),

    // Teachers
    getTeachers: () => apiCall('/teachers'),
    createTeacher: (data) => apiCall('/teachers', 'POST', data),
    updateTeacher: (id, data) => apiCall(`/teachers/${id}`, 'PUT', data),
    deleteTeacher: (id) => apiCall(`/teachers/${id}`, 'DELETE'),
    getWorkload: (id) => apiCall(`/teachers/${id}/workload`),

    // Timetable
    generateTimetable: (data) => apiCall('/generate', 'POST', data),
    getTimetables: () => apiCall('/timetables'),
    getTimetable: (id) => apiCall(`/timetables/${id}`),
    deleteTimetable: (id) => apiCall(`/timetables/${id}`, 'DELETE'),
    updateEntry: (id, data) => apiCall(`/timetables/${id}/entry`, 'PUT', data),
    getConflicts: (id) => apiCall(`/timetables/${id}/conflicts`),

    // Slots & Rooms
    getSlots: () => apiCall('/slots'),

    // Export
    exportUrl: (type, id) => `${API_BASE}/export/${type}/${id}`,

    // Analytics
    getWorkloadAnalytics: () => apiCall('/analytics/workload'),
    getSubjectAnalytics: () => apiCall('/analytics/subjects'),
};
