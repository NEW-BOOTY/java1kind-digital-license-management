# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Tests for Digital License Management Platform (J1K-MS-DLM-010)"""
import sys, os, pytest
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

@pytest.fixture
def app():
    import sys as _sys
    _sys.modules.pop('app', None)
    os.environ['DATABASE_URL'] = 'sqlite://'
    from app import create_app, db
    application = create_app(testing=True)
    with application.app_context(): db.create_all(); yield application; db.drop_all()

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def auth_client(app, client):
    from app import db, User
    with app.app_context(): u=User(username='admin',email='admin@test.com'); u.set_password('pass123'); db.session.add(u); db.session.commit()
    client.post('/login', data={'username':'admin','password':'pass123'}); return client

def test_app_creates(app): assert app is not None
def test_db_init(app):
    from app import User
    with app.app_context(): assert User.query.count() == 0
def test_login_200(client, app):
    from app import db, User
    with app.app_context(): u=User(username='a',email='a@a.com'); u.set_password('p'); db.session.add(u); db.session.commit()
    assert client.get('/login').status_code == 200
def test_setup_200(client): assert client.get('/setup').status_code == 200
def test_first_run_redirect(client):
    r=client.get('/', follow_redirects=False); assert r.status_code in (301,302) and b'setup' in r.headers.get('Location','').encode()
def test_create_admin(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'pass1234'}, follow_redirects=True)
    from app import User
    with app.app_context(): assert User.query.count() == 1
def test_authenticate(client, app):
    from app import db, User
    with app.app_context(): u=User(username='admin',email='admin@test.com'); u.set_password('pass'); db.session.add(u); db.session.commit()
    assert client.post('/login', data={'username':'admin','password':'pass'}, follow_redirects=True).status_code == 200
def test_dashboard_requires_auth(client): assert client.get('/', follow_redirects=False).status_code in (301,302)
def test_add_license(auth_client, app):
    auth_client.post('/licenses', data={'name':'Adobe CC','total_seats':'5','cost':'600','license_type':'subscription'}, follow_redirects=True)
    from app import SoftwareLicense
    with app.app_context(): assert SoftwareLicense.query.filter_by(name='Adobe CC').count() == 1
def test_license_default_active(app):
    from app import db, SoftwareLicense
    with app.app_context(): l=SoftwareLicense(name='T',total_seats=1); db.session.add(l); db.session.commit(); assert l.status=='active'
def test_add_vendor(auth_client, app):
    auth_client.post('/vendors', data={'name':'Microsoft','website':'https://ms.com','support_email':'s@ms.com'}, follow_redirects=True)
    from app import Vendor
    with app.app_context(): assert Vendor.query.filter_by(name='Microsoft').count() == 1
def test_assign_seat(auth_client, app):
    from app import db, SoftwareLicense
    with app.app_context(): l=SoftwareLicense(name='Slack',total_seats=10); db.session.add(l); db.session.commit(); lid=l.id
    auth_client.post(f'/licenses/{lid}/assign', data={'assigned_to':'john@co.com','seat_name':'S1'}, follow_redirects=True)
    from app import Seat, Assignment
    with app.app_context(): assert Seat.query.filter_by(license_id=lid,is_assigned=True).count()==1 and Assignment.query.count()==1
def test_schedule_renewal(auth_client, app):
    from app import db, SoftwareLicense
    with app.app_context(): l=SoftwareLicense(name='Zoom',total_seats=5); db.session.add(l); db.session.commit(); lid=l.id
    ny=(date.today()+timedelta(days=365)).isoformat()
    auth_client.post('/renewals', data={'license_id':str(lid),'renewal_date':ny,'cost':'299'}, follow_redirects=True)
    from app import Renewal
    with app.app_context(): assert Renewal.query.filter_by(license_id=lid).count() == 1
def test_seat_tracking(app):
    from app import db, SoftwareLicense, Seat
    with app.app_context():
        l=SoftwareLicense(name='GitHub',total_seats=3); db.session.add(l); db.session.commit()
        for i in range(3): db.session.add(Seat(license_id=l.id,seat_name=f'S{i+1}',is_assigned=(i<2)))
        db.session.commit()
        assert Seat.query.filter_by(license_id=l.id,is_assigned=True).count()==2
def test_data_persists(app):
    from app import db, SoftwareLicense
    with app.app_context(): l=SoftwareLicense(name='P'); db.session.add(l); db.session.commit(); lid=l.id
    with app.app_context(): assert db.session.get(SoftwareLicense, lid).name == 'P'

def test_seat_limit_and_missing_license(auth_client, app):
    from app import db, SoftwareLicense, Seat
    with app.app_context():
        l=SoftwareLicense(name='Tiny',total_seats=1); db.session.add(l); db.session.commit(); lid=l.id
    auth_client.post(f'/licenses/{lid}/assign', data={'assigned_to':'one@co.com'})
    auth_client.post(f'/licenses/{lid}/assign', data={'assigned_to':'two@co.com'})
    auth_client.post('/licenses/9999/assign', data={'assigned_to':'ghost@co.com'})
    with app.app_context(): assert Seat.query.count() == 1

def test_invalid_license_and_renewal_rejected(auth_client, app):
    from app import SoftwareLicense, Renewal
    for data in [{'name':'X','total_seats':'0'},{'name':'X','total_seats':'abc'},
                 {'name':'X','cost':'-1'},{'name':'X','renewal_date':'junk'},{'name':'X','vendor_id':'9999'}]:
        assert auth_client.post('/licenses', data=data).status_code == 200
    assert auth_client.post('/renewals', data={'license_id':'9999','renewal_date':'2030-01-01','cost':'5'}).status_code == 200
    assert auth_client.post('/renewals', data={'license_id':'1','renewal_date':'junk'}).status_code == 200
    with app.app_context(): assert SoftwareLicense.query.count() == 0 and Renewal.query.count() == 0

def test_weak_setup_password_rejected(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'p'})
    from app import User
    with app.app_context(): assert User.query.count() == 0

def test_csrf_enforced(app):
    app.config['WTF_CSRF_ENABLED']=True
    c=app.test_client()
    assert c.post('/setup', data={'username':'a','email':'a@a.com','password':'pass1234'}).status_code == 400
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
