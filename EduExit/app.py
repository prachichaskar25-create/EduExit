from flask import Flask, render_template, request, redirect, flash, session, send_file
from flask_mysqldb import MySQL
import MySQLdb.cursors
import hashlib, os
from functools import wraps
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER
from io import BytesIO
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.getenv('SECRET_KEY', 'eduexit-secret-key-2026')
app.config['MYSQL_HOST']        = os.getenv('DB_HOST', 'localhost')
app.config['MYSQL_USER']        = os.getenv('DB_USER', 'root')
app.config['MYSQL_PASSWORD']    = os.getenv('DB_PASSWORD', 'system')
app.config['MYSQL_DB']          = os.getenv('DB_NAME', 'eduexit_db')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
mysql = MySQL(app)

# ── helpers ──────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def d(*a, **kw):
        if 'user_id' not in session:
            flash('Please login first.', 'error')
            return redirect('/login')
        return f(*a, **kw)
    return d

def staff_required(f):
    @wraps(f)
    def d(*a, **kw):
        if session.get('role') not in ['admin','staff']:
            flash('Access denied.', 'error')
            return redirect('/dashboard')
        return f(*a, **kw)
    return d

def get_student_record(user_id):
    """Return the students row for this user_id, or None."""
    cur = mysql.connection.cursor()
    cur.execute('SELECT * FROM students WHERE user_id=%s', (user_id,))
    row = cur.fetchone()
    cur.close()
    return row

# ── AUTH ──────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect('/dashboard') if 'user_id' in session else render_template('index.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if 'user_id' in session:
        return redirect('/dashboard')
    if request.method == 'POST':
        email    = request.form.get('email','').strip()
        password = request.form.get('password','')
        cur = mysql.connection.cursor()
        cur.execute('SELECT * FROM users WHERE email=%s AND is_active=1', (email,))
        user = cur.fetchone()
        cur.close()
        if user and hashlib.sha256(password.encode()).hexdigest() == user['password']:
            session.update({'user_id': user['user_id'], 'email': user['email'],
                            'role': user['role'], 'name': user['name']})
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect('/dashboard')
        flash('Invalid email or password.', 'error')
    return render_template('login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name  = request.form.get('name','').strip()
        email = request.form.get('email','').strip()
        pw    = request.form.get('password','')
        role  = request.form.get('role','student')
        if not (name and email and pw):
            flash('All fields required.', 'error')
            return redirect('/register')
        cur = mysql.connection.cursor()
        try:
            cur.execute('INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)',
                        (name, email, hashlib.sha256(pw.encode()).hexdigest(), role))
            mysql.connection.commit()
            flash('Account created! Please login.', 'success')
            return redirect('/login')
        except MySQLdb.IntegrityError:
            flash('Email already registered.', 'error')
        finally:
            cur.close()
    return render_template('register.html')

@app.route('/logout')
def logout():
    name = session.get('name','')
    session.clear()
    flash(f'Goodbye, {name}!', 'success')
    return redirect('/login')

# ── ROUTING ───────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') in ['admin','staff']:
        return redirect('/admin/dashboard')
    return redirect('/student/dashboard')

# ── ADMIN DASHBOARD ───────────────────────────────────────────────────────────

@app.route('/admin/dashboard')
@login_required
@staff_required
def admin_dashboard():
    cur = mysql.connection.cursor()
    cur.execute('SELECT COUNT(*) as c FROM students'); total_students = cur.fetchone()['c']
    cur.execute('SELECT COUNT(*) as c FROM lc_requests'); total_requests = cur.fetchone()['c']
    cur.execute('SELECT COUNT(*) as c FROM lc_requests WHERE status="pending"'); pending = cur.fetchone()['c']
    cur.execute('SELECT COUNT(*) as c FROM lc_requests WHERE status="approved"'); approved = cur.fetchone()['c']
    cur.execute('''SELECT lcr.request_id,s.name,s.roll_number,s.class,
        lcr.request_date,lcr.status,lcr.collection_date
        FROM lc_requests lcr JOIN students s ON lcr.student_id=s.student_id
        ORDER BY lcr.request_date DESC LIMIT 8''')
    recent_requests = cur.fetchall()
    cur.execute('SELECT * FROM students ORDER BY created_at DESC LIMIT 5')
    recent_students = cur.fetchall()
    cur.close()
    return render_template('admin/dashboard.html',
        total_students=total_students, total_requests=total_requests,
        pending=pending, approved=approved,
        recent_requests=recent_requests, recent_students=recent_students)

# ── STUDENT DASHBOARD ─────────────────────────────────────────────────────────

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    student = get_student_record(session['user_id'])
    requests = []
    if student:
        cur = mysql.connection.cursor()
        cur.execute('''SELECT lcr.request_id, lcr.request_date, lcr.status,
            lcr.collection_date, lcr.notes
            FROM lc_requests lcr
            WHERE lcr.student_id=%s ORDER BY lcr.request_date DESC''',
            (student['student_id'],))
        requests = cur.fetchall()
        cur.close()
    return render_template('student/dashboard.html', student=student, requests=requests)

# ── STUDENT MANAGEMENT ────────────────────────────────────────────────────────

@app.route('/admin/students')
@login_required
@staff_required
def view_students():
    search = request.args.get('search','')
    cur = mysql.connection.cursor()
    if search:
        cur.execute('SELECT * FROM students WHERE name LIKE %s OR roll_number LIKE %s ORDER BY name',
                    (f'%{search}%', f'%{search}%'))
    else:
        cur.execute('SELECT * FROM students ORDER BY name')
    students = cur.fetchall()
    cur.close()
    return render_template('admin/students.html', students=students, search=search)

@app.route('/admin/students/add', methods=['GET','POST'])
@login_required
@staff_required
def add_student():
    if request.method == 'POST':
        linked_email = request.form.get('linked_email','').strip()
        cur = mysql.connection.cursor()
        try:
            linked_user_id = None
            if linked_email:
                cur.execute("SELECT user_id FROM users WHERE email=%s AND role='student'", (linked_email,))
                u = cur.fetchone()
                linked_user_id = u['user_id'] if u else None

            cur.execute('''INSERT INTO students
                (user_id,roll_number,name,class,date_of_birth,father_name,
                 mother_name,contact_number,email,address,admission_date)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
                (linked_user_id,
                 request.form.get('roll_number','').strip(),
                 request.form.get('name','').strip(),
                 request.form.get('class','').strip(),
                 request.form.get('dob','') or None,
                 request.form.get('father_name','').strip(),
                 request.form.get('mother_name','').strip(),
                 request.form.get('contact','').strip(),
                 request.form.get('email','').strip(),
                 request.form.get('address','').strip(),
                 datetime.now().date()))
            mysql.connection.commit()
            flash('Student added successfully!', 'success')
            return redirect('/admin/students')
        except Exception as e:
            flash(f'Error: {e}', 'error')
        finally:
            cur.close()
    # get unlinked student users for dropdown
    cur = mysql.connection.cursor()
    cur.execute("""SELECT u.user_id, u.name, u.email FROM users u
        WHERE u.role='student' AND u.user_id NOT IN
        (SELECT user_id FROM students WHERE user_id IS NOT NULL)""")
    unlinked_users = cur.fetchall()
    cur.close()
    return render_template('admin/add_student.html', unlinked_users=unlinked_users)

@app.route('/admin/students/<int:sid>/delete', methods=['POST'])
@login_required
@staff_required
def delete_student(sid):
    cur = mysql.connection.cursor()
    try:
        cur.execute('DELETE FROM students WHERE student_id=%s', (sid,))
        mysql.connection.commit()
        flash('Student deleted.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'error')
    finally:
        cur.close()
    return redirect('/admin/students')

# ── LEAVING RECORDS ───────────────────────────────────────────────────────────

@app.route('/admin/leaving-records')
@login_required
@staff_required
def view_leaving_records():
    cur = mysql.connection.cursor()
    cur.execute('''SELECT lr.*,s.name,s.roll_number,s.class
        FROM leaving_records lr JOIN students s ON lr.student_id=s.student_id
        ORDER BY lr.created_at DESC''')
    records = cur.fetchall()
    cur.close()
    return render_template('admin/leaving_records.html', records=records)

@app.route('/admin/leaving-records/add', methods=['GET','POST'])
@login_required
@staff_required
def add_leaving_record():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        try:
            cur.execute('''INSERT INTO leaving_records
                (student_id,date_of_leaving,reason_for_leaving,
                 total_fee_paid,behavior_remarks,academic_remarks,created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s)''',
                (request.form.get('student_id'),
                 request.form.get('date_of_leaving'),
                 request.form.get('reason'),
                 request.form.get('fees_paid') or 0,
                 request.form.get('behavior'),
                 request.form.get('academic'),
                 session['user_id']))
            mysql.connection.commit()
            flash('Leaving record added!', 'success')
            return redirect('/admin/leaving-records')
        except Exception as e:
            flash(f'Error: {e}', 'error')
        finally:
            cur.close()
    cur = mysql.connection.cursor()
    cur.execute('SELECT student_id,name,roll_number FROM students ORDER BY name')
    students = cur.fetchall()
    cur.close()
    return render_template('admin/add_leaving_record.html', students=students)

# ── LC REQUEST (STUDENT) ──────────────────────────────────────────────────────

@app.route('/student/request-lc', methods=['GET','POST'])
@login_required
def request_lc():
    student = get_student_record(session['user_id'])

    if request.method == 'POST':
        if not student:
            flash('Your student profile is not set up. Please contact the admin.', 'error')
            return redirect('/student/dashboard')

        record_id   = request.form.get('record_id')
        reason_note = request.form.get('reason_note','')
        sid         = student['student_id']

        cur = mysql.connection.cursor()
        try:
            # block duplicate pending
            cur.execute('SELECT request_id FROM lc_requests WHERE student_id=%s AND status="pending"', (sid,))
            if cur.fetchone():
                flash('You already have a pending LC request. Please wait for admin to process it.', 'error')
            elif not record_id:
                flash('No leaving record selected. Please contact admin to register your departure first.', 'error')
            else:
                cur.execute('INSERT INTO lc_requests (student_id,record_id,status,notes) VALUES (%s,%s,"pending",%s)',
                            (sid, record_id, reason_note))
                mysql.connection.commit()
                flash('LC request submitted successfully! You will be notified once approved.', 'success')
                return redirect('/student/dashboard')
        except Exception as e:
            flash(f'Error: {e}', 'error')
        finally:
            cur.close()

    # load leaving records for this student
    records = []
    if student:
        cur = mysql.connection.cursor()
        cur.execute('SELECT * FROM leaving_records WHERE student_id=%s', (student['student_id'],))
        records = cur.fetchall()
        cur.close()

    return render_template('student/request_lc.html', student=student, records=records)

# ── LC REQUESTS (ADMIN) ───────────────────────────────────────────────────────

@app.route('/admin/lc-requests')
@login_required
@staff_required
def view_lc_requests():
    sf = request.args.get('status','')
    cur = mysql.connection.cursor()
    q = '''SELECT lcr.*,s.name,s.roll_number,s.class
        FROM lc_requests lcr JOIN students s ON lcr.student_id=s.student_id
        {} ORDER BY lcr.request_date DESC'''
    if sf:
        cur.execute(q.format('WHERE lcr.status=%s'), (sf,))
    else:
        cur.execute(q.format(''))
    requests = cur.fetchall()
    cur.close()
    return render_template('admin/lc_requests.html', requests=requests, status_filter=sf)

@app.route('/admin/lc-requests/<int:rid>/approve', methods=['POST'])
@login_required
@staff_required
def approve_lc(rid):
    cd = request.form.get('collection_date','')
    ct = request.form.get('collection_time','10:00')
    if cd:
        cdt = datetime.strptime(f"{cd} {ct}", "%Y-%m-%d %H:%M")
    else:
        cdt = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
        if cdt.weekday() == 6: cdt += timedelta(days=1)
    cur = mysql.connection.cursor()
    try:
        cur.execute('''UPDATE lc_requests SET status="approved",
            issued_date=%s, collection_date=%s, processed_by=%s WHERE request_id=%s''',
            (datetime.now().date(), cdt, session['user_id'], rid))
        mysql.connection.commit()
        cur.execute('INSERT INTO audit_log (user_id,action,table_name,record_id) VALUES (%s,%s,%s,%s)',
                    (session['user_id'],'APPROVE_LC','lc_requests',rid))
        mysql.connection.commit()
        flash(f'LC approved! Collection set for {cdt.strftime("%d %b %Y at %I:%M %p")}.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'error')
    finally:
        cur.close()
    return redirect('/admin/lc-requests')

@app.route('/admin/lc-requests/<int:rid>/reject', methods=['POST'])
@login_required
@staff_required
def reject_lc(rid):
    cur = mysql.connection.cursor()
    try:
        cur.execute('UPDATE lc_requests SET status="rejected",processed_by=%s WHERE request_id=%s',
                    (session['user_id'], rid))
        mysql.connection.commit()
        flash('LC request rejected.', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'error')
    finally:
        cur.close()
    return redirect('/admin/lc-requests')

# ── PDF ───────────────────────────────────────────────────────────────────────

@app.route('/download-lc/<int:rid>')
@login_required
@staff_required          # ← only admin/staff can download PDF
def download_lc(rid):
    cur = mysql.connection.cursor()
    cur.execute('''
        SELECT lcr.request_id,lcr.issued_date,lcr.collection_date,
               s.name AS student_name,s.roll_number,s.class,s.date_of_birth,
               s.father_name,s.mother_name,s.contact_number,s.address,s.admission_date,
               lr.date_of_leaving,lr.reason_for_leaving,lr.total_fee_paid,
               lr.behavior_remarks,lr.academic_remarks,
               sch.school_name,sch.principal_name,sch.address AS school_address,sch.phone AS school_phone
        FROM lc_requests lcr
        JOIN students s ON lcr.student_id=s.student_id
        LEFT JOIN leaving_records lr ON lcr.record_id=lr.record_id
        LEFT JOIN schools sch ON s.school_id=sch.school_id
        WHERE lcr.request_id=%s AND lcr.status="approved"
    ''', (rid,))
    data = cur.fetchone()
    cur.close()
    if not data:
        flash('Approved LC not found.', 'error')
        return redirect('/admin/lc-requests')

    buf  = BytesIO()
    doc  = SimpleDocTemplate(buf, pagesize=A4,
               topMargin=1.2*cm, bottomMargin=1.5*cm,
               leftMargin=1.8*cm, rightMargin=1.8*cm)
    story = []

    navy    = colors.HexColor('#1a3a5c')
    blue2   = colors.HexColor('#2c5282')
    lbg     = colors.HexColor('#f0f4f8')
    mline   = colors.HexColor('#c8d8ea')
    grey    = colors.HexColor('#555')
    green   = colors.HexColor('#0f9e6a')
    white   = colors.white

    def ps(n,**kw):
        b=getSampleStyleSheet()['Normal']
        return ParagraphStyle(n,parent=b,**kw)
    def fmt(d,f='%d %B, %Y'):
        if not d: return 'N/A'
        return d.strftime(f) if hasattr(d,'strftime') else str(d)

    cert_no = f"LC-{rid:04d}-{datetime.now().strftime('%Y')}"
    sch     = data.get('school_name') or 'EduExit School'
    addr    = data.get('school_address') or ''
    phone   = data.get('school_phone') or ''
    prin    = data.get('principal_name') or 'Principal'

    normal  = ps('N', fontSize=9.5, fontName='Helvetica', textColor=colors.HexColor('#333'))
    cw      = [3.8*cm, 6.2*cm, 3.8*cm, 3.2*cm]
    ts      = TableStyle([
        ('FONTNAME',(0,0),(0,-1),'Helvetica-Bold'),
        ('FONTNAME',(2,0),(2,-1),'Helvetica-Bold'),
        ('FONTSIZE',(0,0),(-1,-1),9),
        ('TEXTCOLOR',(0,0),(0,-1),navy),
        ('TEXTCOLOR',(2,0),(2,-1),navy),
        ('BACKGROUND',(0,0),(0,-1),lbg),
        ('BACKGROUND',(2,0),(2,-1),lbg),
        ('GRID',(0,0),(-1,-1),0.5,mline),
        ('PADDING',(0,0),(-1,-1),6),
        ('ROWBACKGROUNDS',(0,0),(-1,-1),[white,colors.HexColor('#f9fafc')]),
    ])

    story += [
        Paragraph(sch.upper(), ps('S',fontSize=17,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=blue2,spaceAfter=3)),
        Paragraph(f"{addr}  |  {phone}", ps('A',fontSize=9,fontName='Helvetica',alignment=TA_CENTER,textColor=grey,spaceAfter=2)),
        HRFlowable(width="100%",thickness=2.5,color=navy),
        Spacer(1,.15*cm),
        Paragraph("LEAVING CERTIFICATE", ps('T',fontSize=20,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=navy,spaceAfter=4,spaceBefore=6)),
        HRFlowable(width="100%",thickness=1,color=mline),
        Spacer(1,.3*cm),
    ]

    mt = Table([[
        Paragraph(f"<b>Cert No:</b> {cert_no}", normal),
        Paragraph(f"<b>Issue Date:</b> {fmt(data.get('issued_date'))}", normal),
        Paragraph(f"<b>Printed:</b> {datetime.now().strftime('%d %b %Y, %I:%M %p')}", normal),
    ]], colWidths=[6*cm,5.5*cm,5.5*cm])
    mt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),lbg),('GRID',(0,0),(-1,-1),0.5,mline),('PADDING',(0,0),(-1,-1),7)]))
    story += [mt, Spacer(1,.35*cm)]

    story.append(Paragraph("STUDENT INFORMATION", ps('SH',fontSize=10,fontName='Helvetica-Bold',textColor=navy,spaceAfter=5)))
    r1=[
        ['Full Name',str(data.get('student_name','')),'Roll No.',str(data.get('roll_number',''))],
        ["Father's Name",str(data.get('father_name','')),"Mother's Name",str(data.get('mother_name',''))],
        ['Class',str(data.get('class','')),'Date of Birth',fmt(data.get('date_of_birth'))],
        ['Admission Date',fmt(data.get('admission_date')),'Contact',str(data.get('contact_number',''))],
        ['Address',str(data.get('address','')),'',''],
    ]
    t1=Table(r1,colWidths=cw); t1.setStyle(ts)
    t1.setStyle(TableStyle(list(ts._cmds)+[('SPAN',(1,4),(3,4))])); story+=[t1,Spacer(1,.3*cm)]

    story.append(Paragraph("DEPARTURE DETAILS", ps('SH2',fontSize=10,fontName='Helvetica-Bold',textColor=navy,spaceAfter=5)))
    fees=data.get('total_fee_paid')
    r2=[
        ['Date of Leaving',fmt(data.get('date_of_leaving')),'Fees Cleared',f"Rs.{float(fees):.2f}" if fees else 'N/A'],
        ['Reason',str(data.get('reason_for_leaving','')),'',''],
        ['Behavior',str(data.get('behavior_remarks','N/A')),'Academic',str(data.get('academic_remarks','N/A'))],
    ]
    t2=Table(r2,colWidths=cw); t2.setStyle(ts)
    t2.setStyle(TableStyle(list(ts._cmds)+[('SPAN',(1,1),(3,1))])); story+=[t2,Spacer(1,.35*cm)]

    cdt=data.get('collection_date')
    if cdt:
        cs=cdt.strftime('%A, %d %B %Y  at  %I:%M %p') if hasattr(cdt,'strftime') else str(cdt)
        cb=Table([[Paragraph(
            f"<b>COLLECTION DATE &amp; TIME</b><br/>"
            f"<font size='13' color='#0f9e6a'>{cs}</font><br/>"
            f"<font size='8' color='#555'>Visit school office with a valid photo ID.</font>",
            ps('C',fontSize=10,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=navy,leading=18)
        )]],colWidths=[17*cm])
        cb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#e6f7f2')),
            ('BOX',(0,0),(-1,-1),1.5,green),('PADDING',(0,0),(-1,-1),12)]))
        story+=[cb,Spacer(1,.35*cm)]

    story.append(Paragraph(
        f"This is to certify that <b>{data.get('student_name','')}</b>, Roll No. <b>{data.get('roll_number','')}</b>, "
        f"studied in Class <b>{data.get('class','')}</b> from {fmt(data.get('admission_date'))} to "
        f"{fmt(data.get('date_of_leaving'))}. The student has cleared all dues.",
        ps('CT',fontSize=9.5,fontName='Helvetica',textColor=colors.HexColor('#333'),leading=15)))
    story.append(Spacer(1,.8*cm))

    sig=Table([['','',''],['_'*22,'_'*22,'_'*22],[
        Paragraph('<b>Class Teacher</b>',ps('s1',fontSize=9,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=navy)),
        Paragraph(f'<b>{prin}</b><br/><font size="8">Principal</font>',ps('s2',fontSize=9,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=navy)),
        Paragraph('<b>School Stamp</b>',ps('s3',fontSize=9,fontName='Helvetica-Bold',alignment=TA_CENTER,textColor=navy)),
    ]],colWidths=[5.5*cm,6*cm,5.5*cm])
    sig.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),('FONTSIZE',(0,0),(-1,-1),9)]))
    story+=[sig,Spacer(1,.4*cm)]
    story.append(HRFlowable(width="100%",thickness=0.5,color=mline))
    story.append(Paragraph(f"Doc: <b>{cert_no}</b> | EduExit LC System | {datetime.now().strftime('%d %b %Y %I:%M %p')} | Valid with official seal.",
        ps('F',fontSize=8,fontName='Helvetica',alignment=TA_CENTER,textColor=grey)))

    doc.build(story)
    buf.seek(0)
    return send_file(buf, mimetype='application/pdf', as_attachment=True,
                     download_name=f'LC_{(data.get("student_name") or "Student").replace(" ","_")}_{cert_no}.pdf')

# ── AUDIT LOG ─────────────────────────────────────────────────────────────────

@app.route('/admin/audit-log')
@login_required
@staff_required
def audit_log():
    cur = mysql.connection.cursor()
    cur.execute('''SELECT al.*,u.name AS user_name,u.role FROM audit_log al
        JOIN users u ON al.user_id=u.user_id ORDER BY al.timestamp DESC LIMIT 100''')
    logs = cur.fetchall()
    cur.close()
    return render_template('admin/audit_log.html', logs=logs)

@app.errorhandler(404)
def not_found(e): return render_template('error.html', code=404, message='Page not found'), 404
@app.errorhandler(500)
def server_error(e): return render_template('error.html', code=500, message='Server error'), 500

if __name__ == '__main__':
    app.run(debug=True)
