// Main JavaScript for Study Planner Web App

document.addEventListener('DOMContentLoaded', function () {
    // 1. Light/Dark Mode Preference handler
    const body = document.body;
    const themeToggleBtn = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const themeText = document.getElementById('theme-text');

    const currentTheme = localStorage.getItem('theme') || 'dark';
    if (currentTheme === 'light') {
        body.classList.add('light-mode');
        if (themeIcon) themeIcon.className = 'fas fa-moon';
        if (themeText) themeText.textContent = 'Dark Mode';
    } else {
        body.classList.remove('light-mode');
        if (themeIcon) themeIcon.className = 'fas fa-sun';
        if (themeText) themeText.textContent = 'Light Mode';
    }

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', function () {
            if (body.classList.contains('light-mode')) {
                body.classList.remove('light-mode');
                localStorage.setItem('theme', 'dark');
                if (themeIcon) themeIcon.className = 'fas fa-sun';
                if (themeText) themeText.textContent = 'Light Mode';
            } else {
                body.classList.add('light-mode');
                localStorage.setItem('theme', 'light');
                if (themeIcon) themeIcon.className = 'fas fa-moon';
                if (themeText) themeText.textContent = 'Dark Mode';
            }
        });
    }

    // 2. Responsive Sidebar toggler
    const sidebar = document.querySelector('.sidebar');
    const toggleSidebarBtn = document.getElementById('toggle-sidebar');
    if (toggleSidebarBtn && sidebar) {
        toggleSidebarBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }

    // Close sidebar on click outside in mobile
    document.addEventListener('click', function (e) {
        if (window.innerWidth < 992 && sidebar && sidebar.classList.contains('show')) {
            if (!sidebar.contains(e.target) && !toggleSidebarBtn.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        }
    });

    // 3. Pomodoro Timer Implementation
    let timerInterval = null;
    let secondsLeft = 25 * 60; // default 25 mins
    let totalSeconds = 25 * 60;
    let isPaused = true;
    let isWorkSession = true; // Work vs Break

    const minutesEl = document.getElementById('pomo-minutes');
    const secondsEl = document.getElementById('pomo-seconds');
    const startBtn = document.getElementById('pomo-start');
    const pauseBtn = document.getElementById('pomo-pause');
    const resetBtn = document.getElementById('pomo-reset');
    const progressBar = document.getElementById('pomo-progress');
    const labelEl = document.getElementById('pomo-label');

    function updateTimerDisplay() {
        let mins = Math.floor(secondsLeft / 60);
        let secs = secondsLeft % 60;
        if (minutesEl) minutesEl.textContent = String(mins).padStart(2, '0');
        if (secondsEl) secondsEl.textContent = String(secs).padStart(2, '0');

        if (progressBar) {
            let percentage = ((totalSeconds - secondsLeft) / totalSeconds) * 100;
            progressBar.style.width = `${percentage}%`;
        }
    }

    if (startBtn) {
        startBtn.addEventListener('click', function () {
            if (isPaused) {
                isPaused = false;
                startBtn.disabled = true;
                pauseBtn.disabled = false;
                timerInterval = setInterval(function () {
                    if (secondsLeft > 0) {
                        secondsLeft--;
                        updateTimerDisplay();
                    } else {
                        // Timer completed
                        clearInterval(timerInterval);
                        isPaused = true;
                        startBtn.disabled = false;
                        pauseBtn.disabled = true;
                        
                        // Play sound alert
                        playAlertSound();

                        // Shift session type
                        if (isWorkSession) {
                            alert("Great work! Time for a short break.");
                            isWorkSession = false;
                            secondsLeft = 5 * 60; // 5 minute break
                            totalSeconds = 5 * 60;
                            if (labelEl) labelEl.textContent = "Break Session";
                        } else {
                            alert("Break over! Let's get back to studying.");
                            isWorkSession = true;
                            secondsLeft = 25 * 60; // 25 minute work
                            totalSeconds = 25 * 60;
                            if (labelEl) labelEl.textContent = "Work Session";
                        }
                        updateTimerDisplay();
                    }
                }, 1000);
            }
        });
    }

    if (pauseBtn) {
        pauseBtn.addEventListener('click', function () {
            isPaused = true;
            clearInterval(timerInterval);
            startBtn.disabled = false;
            pauseBtn.disabled = true;
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener('click', function () {
            isPaused = true;
            clearInterval(timerInterval);
            isWorkSession = true;
            secondsLeft = 25 * 60;
            totalSeconds = 25 * 60;
            if (labelEl) labelEl.textContent = "Work Session";
            if (startBtn) startBtn.disabled = false;
            if (pauseBtn) pauseBtn.disabled = true;
            updateTimerDisplay();
        });
    }

    function playAlertSound() {
        // Simple HTML5 Synth Audio fallback
        try {
            const context = new (window.AudioContext || window.webkitAudioContext)();
            const osc = context.createOscillator();
            const gain = context.createGain();
            osc.connect(gain);
            gain.connect(context.destination);
            osc.frequency.value = 880; // A5 pitch
            gain.gain.setValueAtTime(1, context.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, context.currentTime + 1);
            osc.start();
            osc.stop(context.currentTime + 1);
        } catch (e) {
            console.log("Audio API not supported or user gesture needed:", e);
        }
    }

    // Initialize Timer view
    updateTimerDisplay();

    // 4. Task completion toggles
    const taskCheckboxes = document.querySelectorAll('.task-complete-checkbox');
    taskCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function () {
            const taskId = this.dataset.taskId;
            fetch(`/tasks/toggle/${taskId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    // Toggle text strikethrough or reload to refresh counts
                    const label = document.getElementById(`task-label-${taskId}`);
                    if (label) {
                        if (data.new_status === 'Completed') {
                            label.style.textDecoration = 'line-through';
                            label.style.opacity = '0.5';
                        } else {
                            label.style.textDecoration = 'none';
                            label.style.opacity = '1';
                        }
                    }
                    // Optional page reload if on dashboard to refresh metrics
                    if (window.location.pathname === '/' || window.location.pathname === '/dashboard') {
                        setTimeout(() => window.location.reload(), 300);
                    }
                }
            })
            .catch(err => console.error(err));
        });
    });

    // 5. Notification Engine (overdue/upcoming alerts)
    const notificationBadge = document.getElementById('notification-badge');
    const notificationsContent = document.getElementById('notifications-content');

    function loadNotifications() {
        if (!notificationsContent) return; // Only run if authenticated layout with notifications element exists
        
        fetch('/api/notifications')
        .then(res => {
            if (!res.ok) throw new Error("Not logged in or error fetching");
            return res.json();
        })
        .then(data => {
            if (data && data.length > 0) {
                if (notificationBadge) notificationBadge.style.display = 'block';
                
                let html = '';
                data.forEach(item => {
                    let textClass = 'text-white';
                    if (item.type === 'warning') textClass = 'text-warning';
                    if (item.type === 'danger') textClass = 'text-danger';
                    
                    html += `
                    <li>
                        <div class="dropdown-item py-2 border-bottom border-light-subtle small d-flex flex-column text-wrap" style="background: transparent;">
                            <div class="d-flex align-items-center justify-content-between mb-1">
                                <span class="badge bg-${item.type} text-dark fw-bold" style="font-size: 0.7rem;">${item.title}</span>
                            </div>
                            <div class="${textClass}" style="font-size: 0.8rem;">${item.message}</div>
                        </div>
                    </li>
                    `;
                });
                notificationsContent.innerHTML = html;
            } else {
                if (notificationBadge) notificationBadge.style.display = 'none';
                notificationsContent.innerHTML = '<li><span class="dropdown-item text-secondary small text-center py-3">No notifications</span></li>';
            }
        })
        .catch(err => console.log("Notifications fetch skipped or failed:", err));
    }

    // Load once on start
    loadNotifications();

    // 6. Anonymous Avatar Selector Modal Logic
    const avatarOptions = document.querySelectorAll('.avatar-select-option');
    const hiddenAvatarInput = document.getElementById('selected-avatar-url');

    avatarOptions.forEach(opt => {
        // Add borders to the currently selected option on load
        if (hiddenAvatarInput && opt.dataset.url === hiddenAvatarInput.value) {
            opt.classList.add('border-primary', 'border-3');
        }

        opt.addEventListener('click', function () {
            avatarOptions.forEach(o => o.classList.remove('border-primary', 'border-3'));
            this.classList.add('border-primary', 'border-3');
            if (hiddenAvatarInput) {
                hiddenAvatarInput.value = this.dataset.url;
            }
        });
    });
});
