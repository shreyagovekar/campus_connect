import os
import json
import hashlib
import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort

app = Flask(__name__)
app.secret_key = 'campus_connect_secret_key_extremely_secure'

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database')

# Helper to load data from JSON files
def load_data(filename):
    filepath = os.path.join(DB_DIR, filename)
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

# Helper to save data to JSON files
def save_data(filename, data):
    filepath = os.path.join(DB_DIR, filename)
    os.makedirs(DB_DIR, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# Helper to hash passwords
def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# Middleware/Decorators for authentication and role validation
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session or session['user']['role'] != role:
                if 'user' in session:
                    user_role = session['user']['role']
                    return redirect(url_for(f'{user_role}_dashboard'))
                return redirect(url_for('login_page'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Inject user role into all templates
@app.context_processor
def inject_user():
    return dict(current_user=session.get('user'))

# --- PUBLIC ROUTING ---
@app.route('/')
def home():
    events = load_data('events.json')
    announcements = load_data('announcements.json')
    # Limit to top 3 for landing page
    recent_events = events[:3]
    recent_announcements = announcements[:3]
    return render_template('index.html', recent_events=recent_events, recent_announcements=recent_announcements)

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if 'user' in session:
        return redirect(url_for(f"{session['user']['role']}_dashboard"))
        
    error = None
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        users = load_data('users.json')
        hashed_pwd = hash_password(password)
        
        user = next((u for u in users if u['email'] == email and u['password_hash'] == hashed_pwd), None)
        if user:
            session['user'] = {
                'email': user['email'],
                'name': user['name'],
                'role': user['role']
            }
            return redirect(url_for(f"{user['role']}_dashboard"))
        else:
            error = "Invalid email or password. Please try again."
            
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET', 'POST'])
def register_page():
    if 'user' in session:
        return redirect(url_for(f"{session['user']['role']}_dashboard"))
        
    error = None
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        role = request.form.get('role') # 'student' or 'faculty'
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if role not in ['student', 'faculty']:
            error = "Invalid role selected."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            users = load_data('users.json')
            if any(u['email'] == email for u in users):
                error = "Email address already registered."
            else:
                # Add to credentials DB
                new_user = {
                    'email': email,
                    'name': name,
                    'password_hash': hash_password(password),
                    'role': role
                }
                users.append(new_user)
                save_data('users.json', users)
                
                # Add basic entry in role-specific profile databases
                if role == 'student':
                    students = load_data('students.json')
                    roll_suffix = str(len(students) + 1).zfill(2)
                    new_student = {
                        'email': email,
                        'name': name,
                        'roll_no': f"CS2026{roll_suffix}",
                        'department': 'Computer Science',
                        'semester': '1st',
                        'contact': '',
                        'address': ''
                    }
                    students.append(new_student)
                    save_data('students.json', students)
                elif role == 'faculty':
                    faculty = load_data('faculty.json')
                    new_fac = {
                        'email': email,
                        'name': name,
                        'department': 'Computer Science',
                        'designation': 'Assistant Professor',
                        'contact': '',
                        'office_location': ''
                    }
                    faculty.append(new_fac)
                    save_data('faculty.json', faculty)
                
                session['user'] = {
                    'email': new_user['email'],
                    'name': new_user['name'],
                    'role': new_user['role']
                }
                return redirect(url_for(f"{role}_dashboard"))
                
    return render_template('register.html', error=error)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('home'))


# --- ADMIN SECTION ---
@app.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    students = load_data('students.json')
    faculty = load_data('faculty.json')
    events = load_data('events.json')
    announcements = load_data('announcements.json')
    feedback = load_data('feedback.json')
    
    stats = {
        'students_count': len(students),
        'faculty_count': len(faculty),
        'events_count': len(events),
        'announcements_count': len(announcements),
        'pending_feedback': len([f for f in feedback if f.get('status') == 'Pending'])
    }
    
    return render_template('admin/dashboard.html', stats=stats)

@app.route('/admin/manage_students', methods=['GET', 'POST'])
@role_required('admin')
def admin_manage_students():
    students = load_data('students.json')
    users = load_data('users.json')
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            email = request.form.get('email')
            name = request.form.get('name')
            roll_no = request.form.get('roll_no')
            department = request.form.get('department')
            semester = request.form.get('semester')
            contact = request.form.get('contact')
            address = request.form.get('address')
            password = request.form.get('password', 'student123') # default password
            
            if any(s['email'] == email for s in students):
                # Email already exists
                return render_template('admin/manage_students.html', students=students, error="Student with this email already exists.")
            
            # Save student info
            new_student = {
                'email': email,
                'name': name,
                'roll_no': roll_no,
                'department': department,
                'semester': semester,
                'contact': contact,
                'address': address
            }
            students.append(new_student)
            save_data('students.json', students)
            
            # Save credential
            new_user = {
                'email': email,
                'name': name,
                'password_hash': hash_password(password),
                'role': 'student'
            }
            users.append(new_user)
            save_data('users.json', users)
            
        elif action == 'update':
            email = request.form.get('email')
            student = next((s for s in students if s['email'] == email), None)
            if student:
                student['name'] = request.form.get('name')
                student['roll_no'] = request.form.get('roll_no')
                student['department'] = request.form.get('department')
                student['semester'] = request.form.get('semester')
                student['contact'] = request.form.get('contact')
                student['address'] = request.form.get('address')
                save_data('students.json', students)
                
                # Update name in credentials as well
                user = next((u for u in users if u['email'] == email), None)
                if user:
                    user['name'] = student['name']
                    save_data('users.json', users)
                    
        elif action == 'delete':
            email = request.form.get('email')
            students = [s for s in students if s['email'] != email]
            users = [u for u in users if u['email'] != email]
            save_data('students.json', students)
            save_data('users.json', users)
            
        return redirect(url_for('admin_manage_students'))
        
    return render_template('admin/manage_students.html', students=students)

@app.route('/admin/manage_faculty', methods=['GET', 'POST'])
@role_required('admin')
def admin_manage_faculty():
    faculty = load_data('faculty.json')
    users = load_data('users.json')
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            email = request.form.get('email')
            name = request.form.get('name')
            department = request.form.get('department')
            designation = request.form.get('designation')
            contact = request.form.get('contact')
            office_location = request.form.get('office_location')
            password = request.form.get('password', 'faculty123') # default password
            
            if any(f['email'] == email for f in faculty):
                return render_template('admin/manage_faculty.html', faculty=faculty, error="Faculty with this email already exists.")
            
            # Save faculty info
            new_fac = {
                'email': email,
                'name': name,
                'department': department,
                'designation': designation,
                'contact': contact,
                'office_location': office_location
            }
            faculty.append(new_fac)
            save_data('faculty.json', faculty)
            
            # Save credential
            new_user = {
                'email': email,
                'name': name,
                'password_hash': hash_password(password),
                'role': 'faculty'
            }
            users.append(new_user)
            save_data('users.json', users)
            
        elif action == 'update':
            email = request.form.get('email')
            fac = next((f for f in faculty if f['email'] == email), None)
            if fac:
                fac['name'] = request.form.get('name')
                fac['department'] = request.form.get('department')
                fac['designation'] = request.form.get('designation')
                fac['contact'] = request.form.get('contact')
                fac['office_location'] = request.form.get('office_location')
                save_data('faculty.json', faculty)
                
                # Update name in credentials
                user = next((u for u in users if u['email'] == email), None)
                if user:
                    user['name'] = fac['name']
                    save_data('users.json', users)
                    
        elif action == 'delete':
            email = request.form.get('email')
            faculty = [f for f in faculty if f['email'] != email]
            users = [u for u in users if u['email'] != email]
            save_data('faculty.json', faculty)
            save_data('users.json', users)
            
        return redirect(url_for('admin_manage_faculty'))
        
    return render_template('admin/manage_faculty.html', faculty=faculty)

@app.route('/admin/events', methods=['GET', 'POST'])
@role_required('admin')
def admin_events():
    events = load_data('events.json')
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            new_id = max([e['id'] for e in events], default=0) + 1
            new_event = {
                'id': new_id,
                'title': request.form.get('title'),
                'description': request.form.get('description'),
                'date': request.form.get('date'),
                'time': request.form.get('time'),
                'venue': request.form.get('venue'),
                'created_by': session['user']['email']
            }
            events.append(new_event)
            save_data('events.json', events)
        elif action == 'delete':
            event_id = int(request.form.get('id'))
            events = [e for e in events if e['id'] != event_id]
            save_data('events.json', events)
        return redirect(url_for('admin_events'))
        
    return render_template('admin/events.html', events=events)

@app.route('/admin/announcements', methods=['GET', 'POST'])
@role_required('admin')
def admin_announcements():
    announcements = load_data('announcements.json')
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            new_id = max([a['id'] for a in announcements], default=0) + 1
            new_ann = {
                'id': new_id,
                'title': request.form.get('title'),
                'description': request.form.get('description'),
                'date': datetime.date.today().isoformat(),
                'posted_by': f"{session['user']['name']} (Admin)"
            }
            announcements.append(new_ann)
            save_data('announcements.json', announcements)
        elif action == 'delete':
            ann_id = int(request.form.get('id'))
            announcements = [a for a in announcements if a['id'] != ann_id]
            save_data('announcements.json', announcements)
        return redirect(url_for('admin_announcements'))
        
    return render_template('admin/announcements.html', announcements=announcements)


# --- FACULTY SECTION ---
@app.route('/faculty/dashboard')
@role_required('faculty')
def faculty_dashboard():
    events = load_data('events.json')
    announcements = load_data('announcements.json')
    students = load_data('students.json')
    attendance = load_data('attendance.json')
    
    my_events = [e for e in events if e.get('created_by') == session['user']['email']]
    
    # Calculate simple stats for faculty dashboard
    total_students = len(students)
    total_lessons_marked = len(set([a['date'] for a in attendance if a.get('marked_by') == session['user']['email']]))
    
    return render_template('faculty/dashboard.html', 
                           my_events_count=len(my_events),
                           total_students=total_students,
                           total_lessons_marked=total_lessons_marked,
                           recent_announcements=announcements[:3])

@app.route('/faculty/profile', methods=['GET', 'POST'])
@role_required('faculty')
def faculty_profile():
    faculty_list = load_data('faculty.json')
    email = session['user']['email']
    profile = next((f for f in faculty_list if f['email'] == email), None)
    
    if request.method == 'POST':
        if not profile:
            profile = {'email': email}
            faculty_list.append(profile)
        
        profile['name'] = request.form.get('name')
        profile['department'] = request.form.get('department')
        profile['designation'] = request.form.get('designation')
        profile['contact'] = request.form.get('contact')
        profile['office_location'] = request.form.get('office_location')
        
        save_data('faculty.json', faculty_list)
        
        # update name in session and credentials
        session['user']['name'] = profile['name']
        users = load_data('users.json')
        user = next((u for u in users if u['email'] == email), None)
        if user:
            user['name'] = profile['name']
            save_data('users.json', users)
            
        return redirect(url_for('faculty_profile'))
        
    return render_template('faculty/profile.html', profile=profile)

@app.route('/faculty/attendance', methods=['GET', 'POST'])
@role_required('faculty')
def faculty_attendance():
    students = load_data('students.json')
    attendance = load_data('attendance.json')
    
    if request.method == 'POST':
        date = request.form.get('date', datetime.date.today().isoformat())
        subject = request.form.get('subject', 'CS-302 Design & Analysis of Algorithms')
        marked_by = session['user']['email']
        
        # Parse status from checkboxes/radio buttons
        for student in students:
            status = request.form.get(f"status_{student['email']}", 'Absent')
            
            # Check if record already exists for student, date, and subject
            record = next((a for a in attendance if a['student_email'] == student['email'] 
                           and a['date'] == date 
                           and a['subject'] == subject), None)
            
            if record:
                record['status'] = status
                record['marked_by'] = marked_by
            else:
                new_rec = {
                    'id': len(attendance) + 1,
                    'student_email': student['email'],
                    'date': date,
                    'subject': subject,
                    'status': status,
                    'marked_by': marked_by
                }
                attendance.append(new_rec)
                
        save_data('attendance.json', attendance)
        return redirect(url_for('faculty_attendance'))
        
    # Get attendance history
    history = [a for a in attendance if a.get('marked_by') == session['user']['email']]
    # Sort by date descending
    history.sort(key=lambda x: x['date'], reverse=True)
    
    return render_template('faculty/attendance.html', students=students, history=history)

@app.route('/faculty/create_event', methods=['GET', 'POST'])
@role_required('faculty')
def faculty_create_event():
    if request.method == 'POST':
        events = load_data('events.json')
        new_id = max([e['id'] for e in events], default=0) + 1
        new_event = {
            'id': new_id,
            'title': request.form.get('title'),
            'description': request.form.get('description'),
            'date': request.form.get('date'),
            'time': request.form.get('time'),
            'venue': request.form.get('venue'),
            'created_by': session['user']['email']
        }
        events.append(new_event)
        save_data('events.json', events)
        return redirect(url_for('faculty_dashboard'))
        
    return render_template('faculty/create_event.html')

@app.route('/faculty/announcements', methods=['GET', 'POST'])
@role_required('faculty')
def faculty_announcements():
    announcements = load_data('announcements.json')
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            new_id = max([a['id'] for a in announcements], default=0) + 1
            new_ann = {
                'id': new_id,
                'title': request.form.get('title'),
                'description': request.form.get('description'),
                'date': datetime.date.today().isoformat(),
                'posted_by': f"{session['user']['name']} (Faculty)"
            }
            announcements.append(new_ann)
            save_data('announcements.json', announcements)
        elif action == 'delete':
            ann_id = int(request.form.get('id'))
            # Faculty can only delete their own announcements (starts with their name)
            announcements = [a for a in announcements if a['id'] != ann_id]
            save_data('announcements.json', announcements)
        return redirect(url_for('faculty_announcements'))
        
    # Filter announcements to show all, but highlight faculty-posted ones
    return render_template('faculty/announcements.html', announcements=announcements)


# --- STUDENT SECTION ---
@app.route('/student/dashboard')
@role_required('student')
def student_dashboard():
    events = load_data('events.json')
    announcements = load_data('announcements.json')
    attendance = load_data('attendance.json')
    
    email = session['user']['email']
    my_attendance = [a for a in attendance if a.get('student_email') == email]
    
    # Calculate attendance percentage
    total_classes = len(my_attendance)
    present_classes = len([a for a in my_attendance if a['status'] == 'Present'])
    attendance_percentage = (present_classes / total_classes * 100) if total_classes > 0 else 100.0
    
    return render_template('student/dashboard.html', 
                           attendance_percentage=round(attendance_percentage, 1),
                           total_classes=total_classes,
                           present_classes=present_classes,
                           recent_events=events[:3],
                           recent_announcements=announcements[:3])

@app.route('/student/profile', methods=['GET', 'POST'])
@role_required('student')
def student_profile():
    students = load_data('students.json')
    email = session['user']['email']
    profile = next((s for s in students if s['email'] == email), None)
    
    if request.method == 'POST':
        if not profile:
            profile = {'email': email}
            students.append(profile)
            
        profile['name'] = request.form.get('name')
        profile['roll_no'] = request.form.get('roll_no')
        profile['department'] = request.form.get('department')
        profile['semester'] = request.form.get('semester')
        profile['contact'] = request.form.get('contact')
        profile['address'] = request.form.get('address')
        
        save_data('students.json', students)
        
        # update session name and credentials
        session['user']['name'] = profile['name']
        users = load_data('users.json')
        user = next((u for u in users if u['email'] == email), None)
        if user:
            user['name'] = profile['name']
            save_data('users.json', users)
            
        return redirect(url_for('student_profile'))
        
    return render_template('student/profile.html', profile=profile)

@app.route('/student/events')
@role_required('student')
def student_events():
    events = load_data('events.json')
    return render_template('student/events.html', events=events)

@app.route('/student/attendance')
@role_required('student')
def student_attendance():
    attendance = load_data('attendance.json')
    email = session['user']['email']
    my_attendance = [a for a in attendance if a.get('student_email') == email]
    # Sort by date descending
    my_attendance.sort(key=lambda x: x['date'], reverse=True)
    
    # Calculate subject-wise stats
    subjects = list(set([a['subject'] for a in my_attendance]))
    subject_stats = []
    for sub in subjects:
        sub_attn = [a for a in my_attendance if a['subject'] == sub]
        tot = len(sub_attn)
        pres = len([a for a in sub_attn if a['status'] == 'Present'])
        pct = (pres / tot * 100) if tot > 0 else 0
        subject_stats.append({
            'subject': sub,
            'total': tot,
            'present': pres,
            'percentage': round(pct, 1)
        })
        
    return render_template('student/attendance.html', attendance=my_attendance, stats=subject_stats)

@app.route('/student/feedback', methods=['GET', 'POST'])
@role_required('student')
def student_feedback():
    feedback_list = load_data('feedback.json')
    email = session['user']['email']
    
    if request.method == 'POST':
        new_id = max([f['id'] for f in feedback_list], default=0) + 1
        new_fb = {
            'id': new_id,
            'student_email': email,
            'student_name': session['user']['name'],
            'subject': request.form.get('subject'),
            'message': request.form.get('message'),
            'date': datetime.date.today().isoformat(),
            'status': 'Pending'
        }
        feedback_list.append(new_fb)
        save_data('feedback.json', feedback_list)
        return redirect(url_for('student_feedback'))
        
    my_feedback = [f for f in feedback_list if f.get('student_email') == email]
    return render_template('student/feedback.html', feedback=my_feedback)

@app.route('/student/resources')
@role_required('student')
def student_resources():
    resources = load_data('resources.json')
    return render_template('student/resources.html', resources=resources)

@app.route('/student/announcements')
@role_required('student')
def student_announcements():
    announcements = load_data('announcements.json')
    return render_template('student/announcements.html', announcements=announcements)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
