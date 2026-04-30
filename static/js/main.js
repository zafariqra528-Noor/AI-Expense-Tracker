/**
 * AI-Powered Expense Tracker - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initAlerts();
    initSidebar();
    initAIAssistant();
    initCharts();
    initFormValidation();
    initDatePickers();
});

// ============================================
// ALERTS
// ============================================

function initAlerts() {
    const alerts = document.querySelectorAll('.alert');
    
    alerts.forEach(alert => {
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            dismissAlert(alert);
        }, 5000);
        
        // Manual dismiss
        const closeBtn = alert.querySelector('.alert-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => dismissAlert(alert));
        }
    });
}

function dismissAlert(alert) {
    alert.style.opacity = '0';
    alert.style.transform = 'translateY(-10px)';
    setTimeout(() => alert.remove(), 300);
}

// ============================================
// SIDEBAR MOBILE TOGGLE
// ============================================

function initSidebar() {
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
        });
        
        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 1024 && 
                !sidebar.contains(e.target) && 
                !sidebarToggle.contains(e.target)) {
                sidebar.classList.remove('open');
            }
        });
    }
}

// ============================================
// AI ASSISTANT
// ============================================

function initAIAssistant() {
    const titleInput = document.getElementById('title');
    const amountInput = document.getElementById('amount');
    const descriptionInput = document.getElementById('description');
    const categorySelect = document.getElementById('category_id');
    const aiBox = document.getElementById('aiSuggestionBox');
    const aiContent = document.getElementById('aiSuggestionContent');
    
    if (!titleInput || !aiBox) return;
    
    let debounceTimer;
    
    function requestAISuggestion() {
        const title = titleInput.value.trim();
        const amount = parseFloat(amountInput.value) || 0;
        const description = descriptionInput ? descriptionInput.value.trim() : '';
        
        if (title.length < 3) {
            aiBox.classList.remove('visible');
            return;
        }
        
        // Show loading
        aiBox.classList.add('visible');
        aiContent.innerHTML = '<div class="spinner"></div> Analyzing with AI...';
        
        fetch('/api/ai-suggest', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                title: title,
                description: description,
                amount: amount
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayAISuggestion(data);
            }
        })
        .catch(error => {
            console.error('AI suggestion error:', error);
            aiBox.classList.remove('visible');
        });
    }
    
    function displayAISuggestion(data) {
        const confidenceClass = data.confidence > 0.7 ? 'high' : 
                               data.confidence > 0.4 ? 'medium' : 'low';
        
        let html = `
            <div class="ai-header">
                <span>🤖</span>
                <span>AI Suggestion</span>
            </div>
            <div class="ai-content">
                <p><strong>Category:</strong> ${data.category_name}</p>
                <p>${data.message}</p>
        `;
        
        if (data.suggested_tags && data.suggested_tags.length > 0) {
            html += `<p><strong>Suggested Tags:</strong> ${data.suggested_tags.join(', ')}</p>`;
        }
        
        html += `
                <div class="ai-confidence ${confidenceClass}">
                    <span>Confidence: ${(data.confidence * 100).toFixed(0)}%</span>
                </div>
            </div>
        `;
        
        aiContent.innerHTML = html;
        
        // Auto-select category if high confidence and user hasn't manually selected
        if (data.confidence > 0.7 && categorySelect && !categorySelect.dataset.userSelected) {
            categorySelect.value = data.category_id;
            categorySelect.style.borderColor = 'var(--success)';
            setTimeout(() => {
                categorySelect.style.borderColor = '';
            }, 2000);
        }
    }
    
    // Debounced input handler
    function debouncedSuggest() {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(requestAISuggestion, 800);
    }
    
    titleInput.addEventListener('input', debouncedSuggest);
    if (amountInput) amountInput.addEventListener('input', debouncedSuggest);
    if (descriptionInput) descriptionInput.addEventListener('input', debouncedSuggest);
    
    // Mark category as user-selected if changed manually
    if (categorySelect) {
        categorySelect.addEventListener('change', function() {
            this.dataset.userSelected = 'true';
        });
    }
}

// ============================================
// CHARTS
// ============================================

function initCharts() {
    // Category Distribution Chart
    const categoryChartCanvas = document.getElementById('categoryChart');
    if (categoryChartCanvas && typeof Chart !== 'undefined') {
        initCategoryChart(categoryChartCanvas);
    }
    
    // Monthly Trend Chart
    const trendChartCanvas = document.getElementById('trendChart');
    if (trendChartCanvas && typeof Chart !== 'undefined') {
        initTrendChart(trendChartCanvas);
    }
    
    // Daily Spending Chart
    const dailyChartCanvas = document.getElementById('dailyChart');
    if (dailyChartCanvas && typeof Chart !== 'undefined') {
        initDailyChart(dailyChartCanvas);
    }
}

function initCategoryChart(canvas) {
    const data = JSON.parse(canvas.dataset.chart || '[]');
    
    new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: data.map(d => d.name),
            datasets: [{
                data: data.map(d => d.amount),
                backgroundColor: data.map(d => d.color),
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 15,
                        usePointStyle: true,
                        font: { size: 12 }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: $${value.toFixed(2)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

function initTrendChart(canvas) {
    const data = JSON.parse(canvas.dataset.chart || '[]');
    
    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: data.map(d => d.month),
            datasets: [{
                label: 'Spending',
                data: data.map(d => d.amount),
                backgroundColor: 'rgba(79, 70, 229, 0.8)',
                borderColor: 'rgba(79, 70, 229, 1)',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toFixed(0);
                        }
                    }
                }
            }
        }
    });
}

function initDailyChart(canvas) {
    const data = JSON.parse(canvas.dataset.chart || '[]');
    
    new Chart(canvas, {
        type: 'line',
        data: {
            labels: data.map(d => {
                const date = new Date(d.date);
                return `${date.getMonth() + 1}/${date.getDate()}`;
            }),
            datasets: [{
                label: 'Daily Spending',
                data: data.map(d => d.amount),
                borderColor: 'rgba(6, 182, 212, 1)',
                backgroundColor: 'rgba(6, 182, 212, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 3,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toFixed(0);
                        }
                    }
                }
            }
        }
    });
}

// ============================================
// FORM VALIDATION
// ============================================

function initFormValidation() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

// ============================================
// DATE PICKERS
// ============================================

function initDatePickers() {
    const dateInputs = document.querySelectorAll('input[type="date"]');
    
    dateInputs.forEach(input => {
        // Ensure max date is today for expense dates
        if (input.id === 'date') {
            const today = new Date().toISOString().split('T')[0];
            input.setAttribute('max', today);
        }
    });
}

// ============================================
// UTILITIES
// ============================================

function getCsrfToken() {
    const token = document.querySelector('input[name="csrf_token"]');
    return token ? token.value : '';
}

function confirmDelete(expenseTitle) {
    return confirm(`Are you sure you want to delete "${expenseTitle}"?\n\nThis action cannot be undone.`);
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

// Export for global access
window.ExpenseTracker = {
    dismissAlert,
    confirmDelete,
    formatCurrency
};