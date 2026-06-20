from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timedelta
from models import db, User, Subject, Task, Timetable, Goal, Exam

routes = Blueprint('routes', __name__)

def update_streak(user):
    today = date.today()
    if user.last_activity_date == today:
        return # Already active today, no change
    elif user.last_activity_date == today - timedelta(days=1):
        user.study_streak += 1
    else:
        user.study_streak = 1
    user.last_activity_date = today
    db.session.commit()

# --- Auth Routes ---
@routes.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('routes.register'))

        user_exists = User.query.filter((User.username == username) | (User.email == email)).first()
        if user_exists:
            flash('Username or Email already registered.', 'danger')
            return redirect(url_for('routes.register'))

        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password, method='scrypt')
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('routes.login'))

    return render_template('register.html')

@routes.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('routes.dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('routes.login'))

    return render_template('login.html')

@routes.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('routes.login'))

# --- Landing Page ---
@routes.route('/')
def index():
    return render_template('landing.html')

# --- Dashboard Route ---
@routes.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    
    # Calculate stats
    total_subjects = Subject.query.filter_by(user_id=current_user.id).count()
    total_tasks = Task.query.filter_by(user_id=current_user.id).count()
    completed_tasks = Task.query.filter_by(user_id=current_user.id, status='Completed').count()
    pending_tasks = total_tasks - completed_tasks
    
    completion_percentage = 0
    if total_tasks > 0:
        completion_percentage = round((completed_tasks / total_tasks) * 100)

    # Today's timetable
    day_name = today.strftime('%A') # e.g. Monday
    todays_schedule = Timetable.query.filter_by(user_id=current_user.id, day=day_name).all()
    # Sort schedule by start time
    todays_schedule = sorted(todays_schedule, key=lambda x: x.start_time)

    # Today's tasks & Upcoming deadlines
    todays_tasks = Task.query.filter_by(user_id=current_user.id, deadline=today).all()
    upcoming_tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.deadline >= today,
        Task.status == 'Pending'
    ).order_by(Task.deadline.asc()).limit(5).all()

    # Goals and Exams Countdowns
    goals = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.created_at.desc()).all()
    upcoming_exams = Exam.query.filter(
        Exam.user_id == current_user.id,
        Exam.exam_date >= today
    ).order_by(Exam.exam_date.asc()).all()

    # Rule-based AI Study Recommendation
    recommendations = generate_ai_recommendations(total_tasks, completed_tasks, pending_tasks, upcoming_tasks)

    all_subjects = Subject.query.filter_by(user_id=current_user.id).all()

    return render_template('dashboard.html',
                           total_subjects=total_subjects,
                           total_tasks=total_tasks,
                           completed_tasks=completed_tasks,
                           pending_tasks=pending_tasks,
                           completion_percentage=completion_percentage,
                           todays_schedule=todays_schedule,
                           todays_tasks=todays_tasks,
                           upcoming_tasks=upcoming_tasks,
                           goals=goals,
                           upcoming_exams=upcoming_exams,
                           recommendations=recommendations,
                           all_subjects=all_subjects,
                           today=today)

# --- Subject Management ---
@routes.route('/subjects', methods=['GET', 'POST'])
@login_required
def subjects():
    if request.method == 'POST':
        name = request.form.get('subject_name')
        color = request.form.get('color')
        if not name:
            flash('Subject name is required.', 'danger')
        else:
            new_subject = Subject(user_id=current_user.id, subject_name=name, color=color)
            db.session.add(new_subject)
            db.session.commit()
            flash('Subject added successfully!', 'success')
        return redirect(url_for('routes.subjects'))

    all_subjects = Subject.query.filter_by(user_id=current_user.id).all()
    
    # Calculate tasks per subject stats
    subject_stats = []
    for sub in all_subjects:
        total = Task.query.filter_by(user_id=current_user.id, subject_id=sub.id).count()
        completed = Task.query.filter_by(user_id=current_user.id, subject_id=sub.id, status='Completed').count()
        pct = round((completed / total) * 100) if total > 0 else 0
        subject_stats.append({
            'subject': sub,
            'total': total,
            'completed': completed,
            'pct': pct
        })

    return render_template('subjects.html', subject_stats=subject_stats)

@routes.route('/subjects/edit/<int:id>', methods=['POST'])
@login_required
def edit_subject(id):
    subject = Subject.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    name = request.form.get('subject_name')
    color = request.form.get('color')
    if name:
        subject.subject_name = name
        subject.color = color
        db.session.commit()
        flash('Subject updated successfully.', 'success')
    else:
        flash('Subject name cannot be empty.', 'danger')
    return redirect(url_for('routes.subjects'))

@routes.route('/subjects/delete/<int:id>', methods=['POST'])
@login_required
def delete_subject(id):
    subject = Subject.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(subject)
    db.session.commit()
    flash('Subject and associated tasks/schedule deleted.', 'info')
    return redirect(url_for('routes.subjects'))

# --- Task Management ---
@routes.route('/tasks', methods=['GET', 'POST'])
@login_required
def tasks():
    if request.method == 'POST':
        name = request.form.get('task_name')
        description = request.form.get('description')
        subject_id = request.form.get('subject_id')
        priority = request.form.get('priority', 'Medium')
        deadline_str = request.form.get('deadline')

        if not name:
            flash('Task name is required.', 'danger')
            return redirect(url_for('routes.tasks'))

        deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date() if deadline_str else None
        sub_id = int(subject_id) if subject_id and subject_id != "" else None

        new_task = Task(
            user_id=current_user.id,
            subject_id=sub_id,
            task_name=name,
            description=description,
            priority=priority,
            deadline=deadline,
            status='Pending'
        )
        db.session.add(new_task)
        db.session.commit()
        flash('Task added successfully!', 'success')
        return redirect(url_for('routes.tasks'))

    # Filters
    subj_filter = request.args.get('subject')
    priority_filter = request.args.get('priority')
    status_filter = request.args.get('status')

    query = Task.query.filter_by(user_id=current_user.id)
    if subj_filter:
        query = query.filter_by(subject_id=subj_filter)
    if priority_filter:
        query = query.filter_by(priority=priority_filter)
    if status_filter:
        query = query.filter_by(status=status_filter)

    all_tasks = query.order_by(Task.deadline.asc().nullslast()).all()
    all_subjects = Subject.query.filter_by(user_id=current_user.id).all()

    return render_template('tasks.html', tasks=all_tasks, subjects=all_subjects)

@routes.route('/tasks/edit/<int:id>', methods=['POST'])
@login_required
def edit_task(id):
    task = Task.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    task.task_name = request.form.get('task_name')
    task.description = request.form.get('description')
    subj_id = request.form.get('subject_id')
    task.subject_id = int(subj_id) if subj_id else None
    task.priority = request.form.get('priority')
    deadline_str = request.form.get('deadline')
    task.deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date() if deadline_str else None
    db.session.commit()
    flash('Task updated successfully.', 'success')
    return redirect(url_for('routes.tasks'))

@routes.route('/tasks/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_task(id):
    task = Task.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    if task.status == 'Pending':
        task.status = 'Completed'
        task.completed_at = datetime.utcnow()
        update_streak(current_user)
    else:
        task.status = 'Pending'
        task.completed_at = None
    db.session.commit()
    return jsonify({'status': 'success', 'new_status': task.status})

@routes.route('/tasks/delete/<int:id>', methods=['POST'])
@login_required
def delete_task(id):
    task = Task.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted.', 'info')
    return redirect(url_for('routes.tasks'))

# --- Timetable Management ---
@routes.route('/timetable', methods=['GET', 'POST'])
@login_required
def timetable():
    if request.method == 'POST':
        subject_id = request.form.get('subject_id')
        day = request.form.get('day')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')

        if not subject_id or not day or not start_time or not end_time:
            flash('All fields are required.', 'danger')
        else:
            new_slot = Timetable(
                user_id=current_user.id,
                subject_id=subject_id,
                day=day,
                start_time=start_time,
                end_time=end_time
            )
            db.session.add(new_slot)
            db.session.commit()
            flash('Schedule entry added successfully!', 'success')
        return redirect(url_for('routes.timetable'))

    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    # Group timetable entries by day
    timetable_entries = {day: [] for day in days}
    all_entries = Timetable.query.filter_by(user_id=current_user.id).all()
    for entry in all_entries:
        if entry.day in timetable_entries:
            timetable_entries[entry.day].append(entry)

    # Sort each day's entries by start_time
    for day in days:
        timetable_entries[day] = sorted(timetable_entries[day], key=lambda x: x.start_time)

    all_subjects = Subject.query.filter_by(user_id=current_user.id).all()
    return render_template('timetable.html', timetable=timetable_entries, subjects=all_subjects, days=days)

@routes.route('/timetable/delete/<int:id>', methods=['POST'])
@login_required
def delete_timetable_entry(id):
    entry = Timetable.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    flash('Timetable slot deleted.', 'info')
    return redirect(url_for('routes.timetable'))

# --- Goals & Exams ---
@routes.route('/goals/add', methods=['POST'])
@login_required
def add_goal():
    title = request.form.get('title')
    target_date_str = request.form.get('target_date')
    target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date() if target_date_str else None

    if title:
        new_goal = Goal(user_id=current_user.id, title=title, target_date=target_date)
        db.session.add(new_goal)
        db.session.commit()
        flash('Goal added successfully!', 'success')
    return redirect(url_for('routes.dashboard'))

@routes.route('/goals/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_goal(id):
    goal = Goal.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    goal.status = 'Completed' if goal.status == 'Pending' else 'Pending'
    db.session.commit()
    return redirect(url_for('routes.dashboard'))

@routes.route('/goals/delete/<int:id>', methods=['POST'])
@login_required
def delete_goal(id):
    goal = Goal.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(goal)
    db.session.commit()
    flash('Goal deleted.', 'info')
    return redirect(url_for('routes.dashboard'))

@routes.route('/exams/add', methods=['POST'])
@login_required
def add_exam():
    name = request.form.get('exam_name')
    subject_id = request.form.get('subject_id')
    exam_date_str = request.form.get('exam_date')

    if name and subject_id and exam_date_str:
        exam_date = datetime.strptime(exam_date_str, '%Y-%m-%d').date()
        new_exam = Exam(user_id=current_user.id, subject_id=subject_id, exam_name=name, exam_date=exam_date)
        db.session.add(new_exam)
        db.session.commit()
        flash('Exam added!', 'success')
    else:
        flash('Please fill out all fields for the exam.', 'danger')
    return redirect(url_for('routes.dashboard'))

@routes.route('/exams/delete/<int:id>', methods=['POST'])
@login_required
def delete_exam(id):
    exam = Exam.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(exam)
    db.session.commit()
    flash('Exam deadline removed.', 'info')
    return redirect(url_for('routes.dashboard'))

# --- Calendar Page & API ---
@routes.route('/calendar')
@login_required
def calendar():
    all_subjects = Subject.query.filter_by(user_id=current_user.id).all()
    return render_template('calendar.html', subjects=all_subjects)

@routes.route('/api/calendar-events')
@login_required
def calendar_events():
    events = []
    
    # 1. Tasks/Deadlines
    tasks = Task.query.filter(Task.user_id == current_user.id, Task.deadline != None).all()
    for t in tasks:
        color = t.subject.color if t.subject else '#6c757d'
        events.append({
            'id': f'task-{t.id}',
            'title': f'📝 {t.task_name} ({t.priority})',
            'start': t.deadline.isoformat(),
            'color': color,
            'extendedProps': {
                'type': 'task',
                'status': t.status,
                'description': t.description or 'No description'
            }
        })

    # 2. Exams
    exams = Exam.query.filter_by(user_id=current_user.id).all()
    for e in exams:
        color = e.subject.color if e.subject else '#dc3545'
        events.append({
            'id': f'exam-{e.id}',
            'title': f'🎓 Exam: {e.exam_name}',
            'start': e.exam_date.isoformat(),
            'color': '#dc3545', # Red for exams
            'extendedProps': {
                'type': 'exam',
                'subject': e.subject.subject_name
            }
        })

    # 3. Weekly Schedule (Recurring timetable events)
    # We will populate these timetable slots dynamically for the current month/view range.
    # To keep it simple, we generate slots for the surrounding weeks.
    start_param = request.args.get('start')
    end_param = request.args.get('end')
    
    if start_param and end_param:
        start_date = datetime.fromisoformat(start_param[:10]).date()
        end_date = datetime.fromisoformat(end_param[:10]).date()
    else:
        start_date = date.today() - timedelta(days=30)
        end_date = date.today() + timedelta(days=30)

    timetable = Timetable.query.filter_by(user_id=current_user.id).all()
    day_mapping = {
        'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3,
        'Friday': 4, 'Saturday': 5, 'Sunday': 6
    }

    curr = start_date
    while curr <= end_date:
        weekday_name = curr.strftime('%A')
        slots_today = [s for s in timetable if s.day == weekday_name]
        for s in slots_today:
            events.append({
                'id': f'schedule-{s.id}-{curr.isoformat()}',
                'title': f'🕒 {s.subject.subject_name}',
                'start': f'{curr.isoformat()}T{s.start_time}:00',
                'end': f'{curr.isoformat()}T{s.end_time}:00',
                'color': s.subject.color,
                'extendedProps': {
                    'type': 'timetable',
                    'day': s.day
                }
            })
        curr += timedelta(days=1)

    return jsonify(events)

# --- Statistics Page ---
@routes.route('/statistics')
@login_required
def statistics():
    return render_template('statistics.html')

@routes.route('/api/stats-data')
@login_required
def stats_data():
    # Pie: Completed vs Pending
    completed = Task.query.filter_by(user_id=current_user.id, status='Completed').count()
    pending = Task.query.filter_by(user_id=current_user.id, status='Pending').count()

    # Bar: Completed tasks per Subject
    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    sub_names = []
    sub_completed = []
    sub_colors = []
    for s in subjects:
        sub_names.append(s.subject_name)
        comp = Task.query.filter_by(user_id=current_user.id, subject_id=s.id, status='Completed').count()
        sub_completed.append(comp)
        sub_colors.append(s.color)

    # Line: Weekly Study Progress (Completed tasks per day in the last 7 days)
    today = date.today()
    dates_list = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    dates_str = [d.strftime('%a %d') for d in dates_list]
    daily_completed = []

    for d in dates_list:
        # Start and end of the day
        start_dt = datetime.combine(d, datetime.min.time())
        end_dt = datetime.combine(d, datetime.max.time())
        count = Task.query.filter(
            Task.user_id == current_user.id,
            Task.status == 'Completed',
            Task.completed_at >= start_dt,
            Task.completed_at <= end_dt
        ).count()
        daily_completed.append(count)

    return jsonify({
        'pie': {
            'labels': ['Completed', 'Pending'],
            'data': [completed, pending]
        },
        'bar': {
            'labels': sub_names,
            'data': sub_completed,
            'colors': sub_colors
        },
        'line': {
            'labels': dates_str,
            'data': daily_completed
        }
    })

# --- Helper logic for rule-based AI Study Recommendations ---
def generate_ai_recommendations(total_tasks, completed_tasks, pending_tasks, upcoming_tasks):
    recommendations = []
    
    if total_tasks == 0:
        recommendations.append("Welcome! Start by adding your active subjects, and then add your first study task.")
        return recommendations

    completion_rate = (completed_tasks / total_tasks) * 100 if total_tasks > 0 else 0

    # 1. Performance-based
    if completion_rate >= 80:
        recommendations.append("🌟 Amazing job! You've completed over 80% of your tasks. Maintain this momentum!")
    elif completion_rate < 40:
        recommendations.append("⚠️ Your task completion rate is quite low. Try breaking down larger tasks into smaller, manageable sub-tasks.")

    # 2. Urgent deadlines
    high_priority_pending = [t for t in upcoming_tasks if t.priority == 'High']
    if high_priority_pending:
        recommendations.append(f"🔥 Focus: You have high priority tasks due soon. Prioritize working on **{high_priority_pending[0].task_name}**.")

    # 3. Schedule suggestion
    recommendations.append("💡 Study Tip: Use the Pomodoro timer on your Dashboard for 25-minute focused blocks followed by a 5-minute break.")

    # 4. Under-studied subjects
    # (Mock analysis based on completion of tasks per subject)
    return recommendations

# --- Update Avatar ---
@routes.route('/update-avatar', methods=['POST'])
@login_required
def update_avatar():
    avatar_url = request.form.get('avatar_url')
    if avatar_url:
        current_user.avatar = avatar_url
        db.session.commit()
        flash('Avatar updated successfully!', 'success')
    return redirect(request.referrer or url_for('routes.dashboard'))

# --- Notifications API ---
@routes.route('/api/notifications')
@login_required
def get_notifications():
    today = date.today()
    notifications = []

    # 1. Overdue tasks
    overdue_tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.status == 'Pending',
        Task.deadline < today
    ).all()
    for task in overdue_tasks:
        notifications.append({
            'type': 'danger',
            'title': 'Overdue Task!',
            'message': f'"{task.task_name}" was due on {task.deadline.strftime("%b %d")}.'
        })

    # 2. Tasks due today
    today_tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.status == 'Pending',
        Task.deadline == today
    ).all()
    for task in today_tasks:
        notifications.append({
            'type': 'warning',
            'title': 'Due Today',
            'message': f'"{task.task_name}" is due today.'
        })

    # 3. Upcoming exams (in the next 3 days)
    upcoming_exams = Exam.query.filter(
        Exam.user_id == current_user.id,
        Exam.exam_date >= today,
        Exam.exam_date <= today + timedelta(days=3)
    ).all()
    for exam in upcoming_exams:
        days_left = (exam.exam_date - today).days
        days_text = 'today' if days_left == 0 else ('tomorrow' if days_left == 1 else f'in {days_left} days')
        notifications.append({
            'type': 'info',
            'title': 'Upcoming Exam!',
            'message': f'Your {exam.exam_name} exam is {days_text} ({exam.exam_date.strftime("%b %d")}).'
        })

    return jsonify(notifications)

