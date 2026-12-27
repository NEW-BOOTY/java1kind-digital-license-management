# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""JAVA1KIND™ Digital License Management Platform | J1K-MS-DLM-010 | v1.0.0"""
import os, secrets
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timezone, timedelta
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import IntegrityError

def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

DATA_DIR = Path(os.environ.get('DATA_DIR', Path.home() / '.java1kind' / 'J1K-MS-DLM-010'))
DATA_DIR.mkdir(parents=True, exist_ok=True)
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{DATA_DIR}/app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['BRAND_NAME'] = os.environ.get('BRAND_NAME', 'License Manager')
app.config['WTF_CSRF_TIME_LIMIT'] = None
db = SQLAlchemy(app); login_manager = LoginManager(app); login_manager.login_view = 'login'
csrf = CSRFProtect(app)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='user')
    created_at = db.Column(db.DateTime, default=_utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)


from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

class Vendor(db.Model):
    __tablename__ = 'vendors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), unique=True, nullable=False)
    website = db.Column(db.String(500))
    support_email = db.Column(db.String(120))

class SoftwareLicense(db.Model):
    __tablename__ = 'software_licenses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendors.id'))
    license_key = db.Column(db.String(500))
    license_type = db.Column(db.String(30), default='perpetual')
    total_seats = db.Column(db.Integer, default=1)
    purchase_date = db.Column(db.Date)
    renewal_date = db.Column(db.Date)
    cost = db.Column(db.Numeric(12,2), default=Decimal('0.00'))
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=_utcnow)

class Seat(db.Model):
    __tablename__ = 'seats'
    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, db.ForeignKey('software_licenses.id'))
    seat_name = db.Column(db.String(100), nullable=False)
    is_assigned = db.Column(db.Boolean, default=False)

class Assignment(db.Model):
    __tablename__ = 'assignments'
    id = db.Column(db.Integer, primary_key=True)
    seat_id = db.Column(db.Integer, db.ForeignKey('seats.id'))
    assigned_to = db.Column(db.String(200), nullable=False)
    assigned_at = db.Column(db.DateTime, default=_utcnow)

class Renewal(db.Model):
    __tablename__ = 'renewals'
    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, db.ForeignKey('software_licenses.id'))
    renewal_date = db.Column(db.Date, nullable=False)
    cost = db.Column(db.Numeric(12,2))
    completed = db.Column(db.Boolean, default=False)


@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))
def first_run(): return User.query.count() == 0

@app.before_request
def check_setup():
    if request.endpoint in ('setup','static'): return
    if first_run(): return redirect(url_for('setup'))

@app.route('/setup', methods=['GET','POST'])
def setup():
    if not first_run(): return redirect(url_for('dashboard'))
    if request.method == 'POST':
        u,e,p = request.form.get('username','').strip(), request.form.get('email','').strip(), request.form.get('password','')
        if not (u and '@' in e and len(p) >= 8): flash('Username, a valid email, and a password of at least 8 characters are required.','error'); return render_template('setup.html', brand=app.config['BRAND_NAME'])
        user=User(username=u,email=e,role='admin'); user.set_password(p); db.session.add(user); db.session.commit()
        flash('Admin created.','success'); return redirect(url_for('login'))
    return render_template('setup.html', brand=app.config['BRAND_NAME'])

@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user=User.query.filter_by(username=request.form.get('username','').strip()).first()
        if user and user.check_password(request.form.get('password','')): login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid credentials.','error')
    return render_template('login.html', brand=app.config['BRAND_NAME'])

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))


@app.route('/')
@login_required
def dashboard():
    today = date.today()
    total_cost = Decimal(str(db.session.query(db.func.sum(SoftwareLicense.cost)).filter_by(status='active').scalar() or 0)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    stats = dict(total=SoftwareLicense.query.count(), active=SoftwareLicense.query.filter_by(status='active').count(),
                 total_seats=db.session.query(db.func.coalesce(db.func.sum(SoftwareLicense.total_seats),0)).scalar(), assigned=Seat.query.filter_by(is_assigned=True).count(),
                 vendors=Vendor.query.count(),
                 upcoming=Renewal.query.filter(Renewal.renewal_date>=today, Renewal.completed==False).count(),
                 total_cost=total_cost)
    expiring = SoftwareLicense.query.filter(SoftwareLicense.renewal_date>=today, SoftwareLicense.renewal_date<=today+timedelta(days=90), SoftwareLicense.status=='active').order_by(SoftwareLicense.renewal_date).limit(5).all()
    return render_template('dashboard.html', brand=app.config['BRAND_NAME'], stats=stats, expiring=expiring)

@app.route('/licenses', methods=['GET','POST'])
@login_required
def licenses():
    if request.method == 'POST':
        n = request.form.get('name','').strip()
        try:
            if not n: raise ValueError('name')
            vid = int(request.form['vendor_id']) if request.form.get('vendor_id') else None
            if vid is not None and db.session.get(Vendor, vid) is None: raise ValueError('vendor')
            seats = int(request.form.get('total_seats','1'))
            cost = Decimal(request.form.get('cost','0') or '0').quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            ltype = request.form.get('license_type','perpetual')
            if seats < 1 or cost < 0 or ltype not in ('perpetual','subscription'): raise ValueError('values')
            rd = request.form.get('renewal_date','')
            renewal = datetime.strptime(rd,'%Y-%m-%d').date() if rd else None
        except (ValueError, InvalidOperation):
            flash('Enter a name, an existing vendor, at least 1 seat, a non-negative cost, and a valid date.','error')
        else:
            db.session.add(SoftwareLicense(name=n, vendor_id=vid, total_seats=seats, cost=cost,
                                           license_type=ltype, renewal_date=renewal,
                                           license_key=request.form.get('license_key','').strip() or None))
            db.session.commit(); flash('License added.','success')
    return render_template('licenses.html', brand=app.config['BRAND_NAME'],
                           licenses=SoftwareLicense.query.order_by(SoftwareLicense.created_at.desc()).all(),
                           vendors=Vendor.query.all())

@app.route('/licenses/<int:lid>/assign', methods=['POST'])
@login_required
def assign_seat(lid):
    at = request.form.get('assigned_to','').strip()
    sn = request.form.get('seat_name','').strip() or at
    lic = db.session.get(SoftwareLicense, lid)
    if lic is None:
        flash('License not found.','error'); return redirect(url_for('licenses'))
    if at:
        assigned = Seat.query.filter_by(license_id=lid, is_assigned=True).count()
        dup = (db.session.query(Assignment).join(Seat, Assignment.seat_id==Seat.id)
               .filter(Seat.license_id==lid, Assignment.assigned_to==at).first())
        if dup:
            flash(f'{at} already has a seat on this license.','error')
        elif assigned >= (lic.total_seats or 0):
            flash('No seats available on this license.','error')
        else:
            seat=Seat(license_id=lid, seat_name=sn, is_assigned=True); db.session.add(seat); db.session.flush()
            db.session.add(Assignment(seat_id=seat.id, assigned_to=at)); db.session.commit()
            flash(f'Assigned to {at}.','success')
    return redirect(url_for('licenses'))

@app.route('/vendors', methods=['GET','POST'])
@login_required
def vendors():
    if request.method == 'POST':
        n = request.form.get('name','').strip()
        website = request.form.get('website','').strip()
        if n and website and not website.startswith(('https://','http://')):
            flash('Vendor website must start with http:// or https://.','error')
        elif n:
            db.session.add(Vendor(name=n, website=website, support_email=request.form.get('support_email','').strip()))
            try: db.session.commit(); flash('Vendor added.','success')
            except IntegrityError: db.session.rollback(); flash('Already exists.','error')
    return render_template('vendors.html', brand=app.config['BRAND_NAME'], vendors=Vendor.query.all())

@app.route('/renewals', methods=['GET','POST'])
@login_required
def renewals():
    if request.method == 'POST':
        lid, rd = request.form.get('license_id'), request.form.get('renewal_date','')
        try:
            if not (lid and rd): raise ValueError('fields')
            if db.session.get(SoftwareLicense, int(lid)) is None: raise ValueError('license')
            cost = Decimal(request.form.get('cost','0') or '0').quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if cost < 0: raise ValueError('cost')
            rdate = datetime.strptime(rd,'%Y-%m-%d').date()
        except (ValueError, InvalidOperation):
            flash('Choose an existing license, a valid date, and a non-negative cost.','error')
        else:
            db.session.add(Renewal(license_id=int(lid), renewal_date=rdate, cost=cost))
            db.session.commit(); flash('Renewal scheduled.','success')
    return render_template('renewals.html', brand=app.config['BRAND_NAME'],
                           renewals=Renewal.query.order_by(Renewal.renewal_date).all(),
                           licenses=SoftwareLicense.query.filter_by(status='active').all())


def create_app(testing=False):
    if testing: app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI='sqlite:///:memory:', WTF_CSRF_ENABLED=False)
    with app.app_context(): db.create_all()
    return app

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(host=os.environ.get('HOST','127.0.0.1'), port=int(os.environ.get('PORT',5110)), debug=False)
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
