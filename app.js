let questions = [];
let filteredQuestions = [];
let currentPage = 1;
const itemsPerPage = 20;
let charts = {};

// Theme Management
const getTheme = () => localStorage.getItem('isi_theme') || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
const setTheme = (theme) => {
    if (theme === 'dark') {
        document.documentElement.classList.add('dark');
        document.getElementById('theme-icon-dark').classList.add('hidden');
        document.getElementById('theme-icon-light').classList.remove('hidden');
    } else {
        document.documentElement.classList.remove('dark');
        document.getElementById('theme-icon-light').classList.add('hidden');
        document.getElementById('theme-icon-dark').classList.remove('hidden');
    }
    localStorage.setItem('isi_theme', theme);
    
    // Update charts if they exist
    if (Object.keys(charts).length > 0) {
        updateChartTheme();
    }
};

document.getElementById('theme-toggle').addEventListener('click', () => {
    setTheme(document.documentElement.classList.contains('dark') ? 'light' : 'dark');
});

// Local Storage for flagged questions
const getFlagged = () => JSON.parse(localStorage.getItem('isi_flagged') || '[]');
const toggleFlag = (id) => {
    let flagged = getFlagged();
    if (flagged.includes(id)) {
        flagged = flagged.filter(fid => fid !== id);
    } else {
        flagged.push(id);
    }
    localStorage.setItem('isi_flagged', JSON.stringify(flagged));
    renderQuestions();
    
    if (document.getElementById('filter-flagged').checked) {
        applyFilters();
    }
};

// Initialization
document.addEventListener('DOMContentLoaded', async () => {
    setTheme(getTheme());
    lucide.createIcons();
    
    try {
        const response = await fetch('data/merged_all.json');
        if (!response.ok) throw new Error("Failed to fetch data.");
        questions = await response.json();
        
        filteredQuestions = [...questions];
        
        initAnalytics();
        populateFilters();
        setupEventListeners();
        renderMath(); // Render static math in the analytics tab
        
        // Initialize tab based on URL hash
        const hashTab = window.location.hash.replace('#', '');
        if (hashTab === 'practice' || hashTab === 'analytics') {
            switchTab(hashTab);
        } else {
            switchTab('analytics');
        }
        
        // Hide loading state
        document.getElementById('loading-state').classList.add('hidden');
        
        // Listen for hash changes (e.g. browser back button)
        window.addEventListener('hashchange', () => {
            const currentHash = window.location.hash.replace('#', '');
            if (currentHash === 'practice' || currentHash === 'analytics') {
                switchTab(currentHash);
            }
        });
        
    } catch (e) {
        document.getElementById('loading-state').innerHTML = `
            <div class="p-4 rounded-full bg-red-100 dark:bg-red-900/30">
                <i data-lucide="alert-circle" class="w-8 h-8 text-red-500"></i>
            </div>
            <p class="text-red-500 font-medium">Error loading dataset: ${e.message}</p>
            <p class="text-sm text-muted-foreground">Make sure you are running a local server.</p>
        `;
        lucide.createIcons();
    }
});

// Tab Switching
window.switchTab = (tab) => {
    const activeClass = 'tab-active px-4 py-4 text-sm transition-colors hover:text-foreground';
    const inactiveClass = 'text-muted-foreground px-4 py-4 text-sm transition-colors hover:text-foreground';
    
    document.getElementById('nav-analytics').className = tab === 'analytics' ? activeClass : inactiveClass;
    document.getElementById('nav-practice').className = tab === 'practice' ? activeClass : inactiveClass;
        
    document.getElementById('view-analytics').classList.toggle('hidden', tab !== 'analytics');
    document.getElementById('view-practice').classList.toggle('hidden', tab !== 'practice');
    
    if (tab === 'practice') {
        applyFilters();
    }
    
    if (window.location.hash !== `#${tab}`) {
        window.history.replaceState(null, '', `#${tab}`);
    }
};

// Analytics Data Processing
function getChartColors() {
    const isDark = document.documentElement.classList.contains('dark');
    return {
        text: isDark ? '#f8fafc' : '#0f172a',
        grid: isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)',
        primary: isDark ? '#3b82f6' : '#2563eb', // Blue
        primaryGradEnd: isDark ? 'rgba(59, 130, 246, 0.2)' : 'rgba(37, 99, 235, 0.2)',
        accent1: isDark ? '#10b981' : '#059669', // Emerald
        accent2: isDark ? '#f59e0b' : '#d97706', // Amber
        accent3: isDark ? '#8b5cf6' : '#7c3aed', // Violet
    };
}

function updateChartTheme() {
    const colors = getChartColors();
    
    // Update global defaults
    Chart.defaults.color = colors.text;
    Chart.defaults.borderColor = colors.grid;

    Object.values(charts).forEach(chart => {
        if (chart.options.scales) {
            if (chart.options.scales.x) {
                chart.options.scales.x.ticks.color = colors.text;
                chart.options.scales.x.grid.color = colors.grid;
            }
            if (chart.options.scales.y) {
                chart.options.scales.y.ticks.color = colors.text;
                chart.options.scales.y.grid.color = colors.grid;
            }
        }
        chart.update();
    });
}

function initAnalytics() {
    const total = questions.length;
    const topics = new Set(questions.map(q => q.classification?.topic).filter(Boolean));
    const repeats = questions.filter(q => q.metadata?.isRepeating).length;
    
    let allYears = new Set();
    questions.forEach(q => {
        if(q.years) q.years.forEach(y => allYears.add(y));
    });
    
    document.getElementById('stat-total').innerText = total;
    document.getElementById('stat-topics').innerText = topics.size;
    document.getElementById('stat-repeats').innerText = repeats;
    document.getElementById('stat-years').innerText = allYears.size;
    
    // Charts Data Prep
    const yearCounts = {};
    const subjectCounts = {};
    const topicCounts = {};
    
    questions.forEach(q => {
        if (q.years) {
            q.years.forEach(y => { yearCounts[y] = (yearCounts[y] || 0) + 1; });
        }
        const subj = q.classification?.subject || 'Unknown';
        subjectCounts[subj] = (subjectCounts[subj] || 0) + 1;
        
        const topic = q.classification?.topic || 'Unknown';
        topicCounts[topic] = (topicCounts[topic] || 0) + 1;
    });
    
    const subjectsList = Array.from(new Set(questions.map(q => q.classification?.subject).filter(Boolean)));
    
    // Group by Year -> Subject
    const yearSubjectData = {};
    questions.forEach(q => {
        if (q.years) {
            q.years.forEach(y => {
                if (!yearSubjectData[y]) yearSubjectData[y] = {};
                const subj = q.classification?.subject || 'Unknown';
                yearSubjectData[y][subj] = (yearSubjectData[y][subj] || 0) + 1;
            });
        }
    });
    
    const sortedYears = Object.keys(yearSubjectData).sort();
    
    // Prepare datasets for Subject Trends
    const subjectDatasets = subjectsList.map((subj, index) => {
        const data = sortedYears.map(y => yearSubjectData[y][subj] || 0);
        return {
            label: subj,
            data: data,
            backgroundColor: getChartColorByIndex(index, document.documentElement.classList.contains('dark'))
        };
    });
    
    const sortedTopics = Object.entries(topicCounts).sort((a,b) => b[1] - a[1]).slice(0, 10);
    
    renderCharts(sortedYears, subjectDatasets, subjectCounts, sortedTopics);
}

function getChartColorByIndex(index, isDark) {
    const colors = [
        isDark ? '#3b82f6' : '#2563eb', // Blue
        isDark ? '#10b981' : '#059669', // Emerald
        isDark ? '#f59e0b' : '#d97706', // Amber
        isDark ? '#8b5cf6' : '#7c3aed', // Violet
        isDark ? '#ef4444' : '#dc2626', // Red
    ];
    return colors[index % colors.length];
}

function renderCharts(sortedYears, subjectDatasets, subjectCounts, sortedTopics) {
    const colors = getChartColors();
    Chart.defaults.color = colors.text;
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(0, 0, 0, 0.8)';
    Chart.defaults.plugins.tooltip.padding = 12;
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    
    // Subject Trends Chart
    const ctxTrends = document.getElementById('chart-subject-trends').getContext('2d');

    charts.subjectTrends = new Chart(ctxTrends, {
        type: 'bar',
        data: {
            labels: sortedYears,
            datasets: subjectDatasets
        },
        options: { 
            responsive: true, 
            maintainAspectRatio: false, 
            plugins: { 
                legend: { position: 'bottom' },
                tooltip: { mode: 'index', intersect: false }
            },
            scales: {
                x: { stacked: true, grid: { display: false }, ticks: { color: colors.text } },
                y: { stacked: true, beginAtZero: true, grid: { color: colors.grid }, ticks: { color: colors.text } }
            }
        }
    });
    
    // Subject Chart
    const ctxSubj = document.getElementById('chart-subjects').getContext('2d');
    charts.subjects = new Chart(ctxSubj, {
        type: 'doughnut',
        data: {
            labels: Object.keys(subjectCounts),
            datasets: [{
                data: Object.values(subjectCounts),
                backgroundColor: [colors.primary, colors.accent1, colors.accent2, colors.accent3],
                borderWidth: 2,
                borderColor: 'transparent',
                hoverOffset: 4
            }]
        },
        options: { 
            responsive: true, 
            maintainAspectRatio: false, 
            cutout: '75%',
            plugins: {
                legend: { position: 'bottom', labels: { padding: 20, usePointStyle: true, pointStyle: 'circle' } }
            }
        }
    });
    
    // Topic Chart
    const ctxTopic = document.getElementById('chart-topics').getContext('2d');
    let gradientTopic = colors.accent1;

    charts.topics = new Chart(ctxTopic, {
        type: 'bar',
        data: {
            labels: sortedTopics.map(t => t[0]),
            datasets: [{
                label: 'Questions',
                data: sortedTopics.map(t => t[1]),
                backgroundColor: gradientTopic,
                borderRadius: 2,
                borderWidth: 0
            }]
        },
        options: { 
            responsive: true, 
            maintainAspectRatio: false, 
            indexAxis: 'y',
            plugins: { legend: { display: false } },
            scales: {
                x: { beginAtZero: true, grid: { color: colors.grid }, ticks: { color: colors.text } },
                y: { grid: { display: false }, ticks: { color: colors.text } }
            }
        }
    });
}

// Practice Area Logic
function populateFilters() {
    const subjects = new Set();
    const years = new Set();
    
    questions.forEach(q => {
        if (q.classification?.subject) subjects.add(q.classification.subject);
        if (q.years) q.years.forEach(y => years.add(y));
    });
    
    const subjSelect = document.getElementById('filter-subject');
    [...subjects].sort().forEach(s => subjSelect.add(new Option(s, s)));
    
    const yearMinSelect = document.getElementById('filter-year-min');
    const yearMaxSelect = document.getElementById('filter-year-max');
    const sortedYears = [...years].sort((a, b) => a - b);
    
    sortedYears.forEach(y => {
        yearMinSelect.add(new Option(y, y));
        yearMaxSelect.add(new Option(y, y));
    });
    
    // Populate topics initially (all)
    refreshTopicDropdown();
}

function refreshTopicDropdown() {
    const subject = document.getElementById('filter-subject').value;
    const yearMin = document.getElementById('filter-year-min').value;
    const yearMax = document.getElementById('filter-year-max').value;
    const topicSelect = document.getElementById('filter-topic');
    const currentTopic = topicSelect.value;
    
    const minY = yearMin ? parseInt(yearMin) : 0;
    const maxY = yearMax ? parseInt(yearMax) : 9999;
    
    // Get topics that exist for the current subject+year selection
    const relevantTopics = new Set();
    questions.forEach(q => {
        if (subject && q.classification?.subject !== subject) return;
        
        // Year filter check
        if (yearMin || yearMax) {
            if (!q.years || !q.years.some(y => y >= minY && y <= maxY)) return;
        }
        if (q.classification?.topic) relevantTopics.add(q.classification.topic);
    });
    
    topicSelect.innerHTML = '<option value="">All Topics</option>';
    [...relevantTopics].sort().forEach(t => {
        const opt = new Option(t, t);
        if (t === currentTopic) opt.selected = true;
        topicSelect.add(opt);
    });
}

function setupEventListeners() {
    const filters = ['filter-search', 'filter-topic', 'filter-difficulty', 'sort-select'];
    filters.forEach(id => {
        document.getElementById(id).addEventListener('input', applyFilters);
    });
    
    // Subject and year also refresh the topic dropdown first
    document.getElementById('filter-subject').addEventListener('input', () => {
        refreshTopicDropdown();
        applyFilters();
    });
    
    const yearHandler = () => {
        refreshTopicDropdown();
        applyFilters();
    };
    document.getElementById('filter-year-min').addEventListener('input', yearHandler);
    document.getElementById('filter-year-max').addEventListener('input', yearHandler);
    
    document.getElementById('filter-repeating').addEventListener('change', applyFilters);
    document.getElementById('filter-flagged').addEventListener('change', applyFilters);
}

function applyFilters() {
    const search = document.getElementById('filter-search').value.toLowerCase();
    const subject = document.getElementById('filter-subject').value;
    const topic = document.getElementById('filter-topic').value;
    const yearMin = document.getElementById('filter-year-min').value;
    const yearMax = document.getElementById('filter-year-max').value;
    const difficulty = document.getElementById('filter-difficulty').value;
    const repeating = document.getElementById('filter-repeating').checked;
    const flaggedOnly = document.getElementById('filter-flagged').checked;
    
    const sort = document.getElementById('sort-select').value;
    const flaggedList = getFlagged();

    filteredQuestions = questions.filter(q => {
        if (search) {
            const qText = q.content?.questionText || '';
            const optsText = Object.values(q.content?.options || {}).join(' ');
            if (!qText.toLowerCase().includes(search) && !optsText.toLowerCase().includes(search)) return false;
        }
        if (subject && q.classification?.subject !== subject) return false;
        if (topic && q.classification?.topic !== topic) return false;
        
        const minY = yearMin ? parseInt(yearMin) : 0;
        const maxY = yearMax ? parseInt(yearMax) : 9999;
        if (yearMin || yearMax) {
            if (!q.years || !q.years.some(y => y >= minY && y <= maxY)) return false;
        }
        if (difficulty && q.metadata?.difficulty !== difficulty) return false;
        if (repeating && !q.metadata?.isRepeating) return false;
        if (flaggedOnly && !flaggedList.includes(q.id)) return false;
        
        return true;
    });
    
    filteredQuestions.sort((a, b) => {
        if (sort === 'repeats-desc') {
            return (b.metadata?.occurrenceCount || 1) - (a.metadata?.occurrenceCount || 1);
        }
        const aYear = a.years && a.years.length > 0 ? Math.max(...a.years) : 0;
        const bYear = b.years && b.years.length > 0 ? Math.max(...b.years) : 0;
        
        if (sort === 'year-desc') return bYear - aYear;
        if (sort === 'year-asc') return aYear - bYear;
        return 0;
    });
    
    currentPage = 1;
    
    let allYears = [];
    filteredQuestions.forEach(q => {
        if (q.years && Array.isArray(q.years)) {
            allYears.push(...q.years);
        }
    });
    let yearsHtml = '';
    if (allYears.length > 0) {
        const minYear = Math.min(...allYears);
        const maxYear = Math.max(...allYears);
        const yearsText = minYear === maxYear ? minYear : `${minYear}-${maxYear}`;
        yearsHtml = `<span class="ml-3 text-sm font-medium px-2.5 py-0.5 bg-primary/10 text-primary rounded-md border border-primary/20 align-middle">
                        <i data-lucide="calendar-range" class="w-3.5 h-3.5 inline-block mr-1 -mt-0.5"></i>${yearsText}
                     </span>`;
    }
    
    const countEl = document.getElementById('results-count');
    countEl.innerHTML = `${filteredQuestions.length} Questions ${yearsHtml}`;
    
    // Make sure the lucide icon in the new badge gets rendered
    setTimeout(() => lucide.createIcons({ root: countEl }), 0);

    renderQuestions();
}

function renderQuestions() {
    const container = document.getElementById('questions-container');
    container.innerHTML = '';
    
    const start = (currentPage - 1) * itemsPerPage;
    const end = start + itemsPerPage;
    const pageQuestions = filteredQuestions.slice(start, end);
    const flaggedList = getFlagged();
    
    if (pageQuestions.length === 0) {
        container.innerHTML = `
            <div class="flex flex-col items-center justify-center p-12 text-center border-2 border-dashed border-border rounded-xl bg-card/50">
                <div class="p-4 bg-muted rounded-full mb-4">
                    <i data-lucide="search-x" class="w-8 h-8 text-muted-foreground"></i>
                </div>
                <h3 class="text-lg font-semibold text-foreground mb-1">No questions found</h3>
                <p class="text-sm text-muted-foreground">Try adjusting your filters or search terms.</p>
            </div>
        `;
        lucide.createIcons();
        renderPagination();
        return;
    }
    
    pageQuestions.forEach(q => {
        const isFlagged = flaggedList.includes(q.id);
        
        const yearsBadge = q.years && q.years.length > 0 
            ? `<span class="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-slate-600 text-white">
                <i data-lucide="calendar" class="w-3 h-3 mr-1"></i> ${q.years.join(', ')}
               </span>`
            : '';
            
        let optionsHtml = '';
        if (q.content && q.content.options) {
            Object.entries(q.content.options).forEach(([key, val]) => {
                optionsHtml += `
                    <div class="p-3 border border-border rounded-md">
                        <span class="inline-flex items-center justify-center w-6 h-6 rounded bg-muted text-muted-foreground text-xs font-bold mr-2">${key}</span> 
                        <span class="math-content text-foreground">${formatText(val)}</span>
                    </div>
                `;
            });
        }
        
        const diffColor = q.metadata?.difficulty === 'Hard' ? 'text-white bg-red-600' : 
                         (q.metadata?.difficulty === 'Easy' ? 'text-white bg-emerald-600' : 'text-white bg-amber-600');

        const html = `
            <div class="card rounded-md overflow-hidden mb-4">
                <div class="p-4 border-b border-border bg-muted/30 flex justify-between items-start gap-4">
                    <div class="space-y-2 flex-1">
                        <div class="flex flex-wrap gap-2">
                            ${yearsBadge}
                            ${q.classification?.subject ? `<span class="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-indigo-600 text-white">${escapeHtml(q.classification.subject)}</span>` : ''}
                            ${q.classification?.topic ? `<span class="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-blue-600 text-white">${escapeHtml(q.classification.topic)}</span>` : ''}
                            ${q.metadata?.difficulty ? `<span class="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${diffColor}">${q.metadata.difficulty}</span>` : ''}
                            ${q.metadata?.isRepeating ? `<span class="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-purple-600 text-white">Repeated (${q.metadata.occurrenceCount}x)</span>` : ''}
                        </div>
                        <p class="text-sm text-muted-foreground font-mono uppercase tracking-wider">${formatId(q.id)}</p>
                    </div>
                    <button onclick="toggleFlag('${escapeHtml(q.id)}')" class="w-11 h-11 flex items-center justify-center shrink-0 rounded-md border border-border transition-colors hover:bg-muted/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background" title="Flag for review">
                        <i data-lucide="flag" class="w-5 h-5 ${isFlagged ? 'fill-foreground text-foreground' : 'text-muted-foreground'}"></i>
                    </button>
                </div>
                <div class="p-6 space-y-6 bg-card">
                    <div class="text-base leading-relaxed math-content text-foreground">${formatText(q.content?.questionText || '')}</div>
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        ${optionsHtml}
                    </div>
                </div>
            </div>
        `;
        
        const temp = document.createElement('div');
        temp.innerHTML = html.trim();
        container.appendChild(temp.firstChild);
    });
    
    lucide.createIcons();
    renderMath();
    renderPagination();
}

function renderPagination() {
    const totalPages = Math.ceil(filteredQuestions.length / itemsPerPage);
    const container = document.getElementById('pagination');
    container.innerHTML = '';
    
    if (totalPages <= 1) return;
    
    const createBtn = (text, icon, disabled, onClick) => {
        const btn = document.createElement('button');
        btn.className = `flex h-11 items-center justify-center gap-2 px-6 py-2 border border-border rounded-md font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-background ${disabled ? 'opacity-50 cursor-not-allowed bg-muted/50 text-muted-foreground' : 'bg-card text-foreground hover:bg-muted'}`;
        btn.innerHTML = icon === 'left' ? `<i data-lucide="chevron-left" class="w-4 h-4"></i> ${text}` : `${text} <i data-lucide="chevron-right" class="w-4 h-4"></i>`;
        btn.onclick = onClick;
        return btn;
    };
    
    container.appendChild(createBtn('Previous', 'left', currentPage === 1, () => { 
        if(currentPage > 1) { currentPage--; renderQuestions(); window.scrollTo({top: 0, behavior: 'smooth'}); } 
    }));
    
    const info = document.createElement('div');
    info.className = 'flex h-11 items-center justify-center px-6 rounded-lg bg-muted/30 border border-border font-medium text-sm text-foreground';
    info.innerText = `Page ${currentPage} of ${totalPages}`;
    container.appendChild(info);
    
    container.appendChild(createBtn('Next', 'right', currentPage === totalPages, () => { 
        if(currentPage < totalPages) { currentPage++; renderQuestions(); window.scrollTo({top: 0, behavior: 'smooth'}); } 
    }));
    
    lucide.createIcons();
}

function renderMath() {
    const elements = document.querySelectorAll('.math-content');
    elements.forEach(el => {
        renderMathInElement(el, {
            delimiters: [
                {left: '$$', right: '$$', display: true},
                {left: '$', right: '$', display: false},
                {left: '\\(', right: '\\)', display: false},
                {left: '\\[', right: '\\]', display: true}
            ],
            throwOnError: false,
            errorColor: '#ef4444'
        });
    });
}

function escapeHtml(unsafe) {
    if(typeof unsafe !== 'string') return String(unsafe);
    return unsafe.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// Converts escaped text to HTML, preserving line breaks for readability
function formatText(text) {
    if (typeof text !== 'string') return String(text);
    return escapeHtml(text)
        .replace(/\\n/g, '<br>')   // literal \n from JSON strings
        .replace(/\n/g, '<br>');   // actual newline characters
}

// Format composite ID into human-readable badge text
// e.g. "isi-pca-2026-q01&isi-mma-2018-q27" → "ISI PCA 2026 Q01, ISI MMA 2018 Q27"
function formatId(id) {
    if (!id) return '';
    const parts = id.split('&').map(part =>
        part.trim().replace(/-/g, ' ').toUpperCase()
    );
    const joined = parts.join(' &nbsp;·&nbsp; ');
    return `<span class="inline-flex items-center gap-1 text-[10px] font-mono text-muted-foreground">${joined}</span>`;
}

// Modal handling
window.openQuestionModal = (id) => {
    const q = questions.find(q => q.id === id || q.id.includes(id));
    if (!q) return;

    const modal = document.getElementById('question-modal');
    const content = document.getElementById('modal-content');
    
    let optionsHtml = '';
    const labels = ['(A)', '(B)', '(C)', '(D)', '(E)', '(F)'];
    
    if (q.content?.options && Array.isArray(q.content.options)) {
        q.content.options.forEach((opt, idx) => {
            optionsHtml += `
                <div class="flex items-start gap-3 p-3 rounded border border-border bg-background">
                    <span class="font-medium text-foreground shrink-0">${labels[idx] || ''}</span>
                    <div class="math-content text-foreground flex-1 break-words">${formatText(opt)}</div>
                </div>
            `;
        });
    }

    const correctOptionHtml = q.content?.correctOption 
        ? `<div class="mt-4 p-3 bg-emerald-500/10 border border-emerald-500/20 rounded text-emerald-600 dark:text-emerald-400 font-medium text-sm">Correct Option: ${q.content.correctOption}</div>` 
        : '';

    content.innerHTML = `
        <div class="card rounded-md border-border overflow-hidden">
            <div class="bg-muted/30 p-4 border-b border-border flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <span class="px-2 py-1 bg-primary/10 text-primary rounded text-xs font-semibold uppercase tracking-wider">${q.topic || 'Uncategorized'}</span>
                    <span class="text-sm font-medium text-muted-foreground">${q.subject || 'Unknown'}</span>
                </div>
                ${formatId(q.id)}
            </div>
            <div class="p-6 space-y-6 bg-card">
                <div class="text-base leading-relaxed math-content text-foreground">${formatText(q.content?.questionText || '')}</div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    ${optionsHtml}
                </div>
                ${correctOptionHtml}
            </div>
        </div>
    `;

    modal.classList.remove('hidden');
    
    // Use setTimeout to ensure DOM is updated before running KaTeX
    setTimeout(() => {
        lucide.createIcons();
        renderMath();
    }, 10);
};

window.closeQuestionModal = () => {
    document.getElementById('question-modal').classList.add('hidden');
};
