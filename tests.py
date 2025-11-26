import unittest
import logging
from datetime import datetime
from app import app
from db import db
from models import User, Job

test_logger = logging.getLogger('test_logger')
test_logger.setLevel(logging.INFO)
test_handler = logging.FileHandler('logs/tests.log')
test_handler.setFormatter(logging.Formatter(
    '%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))
test_logger.addHandler(test_handler)


class TestJobBoard(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tmp/test.db'
        self.client = app.test_client()

        with app.app_context():
            db.create_all()

            user1 = User(name='Test User', email='test@test.com')
            user1.set_password('password123')
            db.session.add(user1)

            user2 = User(name='Other User', email='other@test.com')
            user2.set_password('password123')
            db.session.add(user2)

            db.session.commit()

            job = Job(
                title='Test Job',
                short_description='Short description for test',
                long_description='Long description of the test job posting',
                company='Test Company',
                salary_min=50000,
                salary_max=70000,
                currency='USD',
                location='Test City',
                category='IT',
                author_id=user1.id
            )
            db.session.add(job)
            db.session.commit()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def login(self, email, password):
        return self.client.post('/login', data={
            'email': email,
            'password': password
        }, follow_redirects=True)

    def logout(self):
        return self.client.get('/logout', follow_redirects=True)

    def test_routes_accessible(self):
        test_logger.info("TEST: Routes accessibility")

        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        test_logger.info("PASS: Home route accessible")

        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        test_logger.info("PASS: About route accessible")

        response = self.client.get('/login')
        self.assertEqual(response.status_code, 200)
        test_logger.info("PASS: Login route accessible")

    def test_login_success_and_failure(self):
        test_logger.info("TEST: User login")

        response = self.login('test@test.com', 'password123')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Login successful', response.data)
        test_logger.info("PASS: Valid login successful")

        self.logout()

        response = self.login('test@test.com', 'wrongpassword')
        self.assertIn(b'Invalid email or password', response.data)
        test_logger.info("PASS: Invalid login rejected")

    def test_cannot_edit_other_user_job(self):
        test_logger.info("TEST: Cannot edit other user's job")

        self.login('other@test.com', 'password123')

        with app.app_context():
            job = Job.query.first()
            response = self.client.get(f'/job/{job.id}/edit',follow_redirects=False)
            self.assertEqual(response.status_code, 403)
            test_logger.info("PASS: User blocked from editing other user's job")

        self.logout()

    def test_cannot_delete_other_user_job(self):
        test_logger.info("TEST: Cannot delete other user's job")

        self.login('other@test.com', 'password123')

        with app.app_context():
            job = Job.query.first()
            response = self.client.post(f'/job/{job.id}/delete',follow_redirects=False)
            self.assertEqual(response.status_code, 403)
            test_logger.info("PASS: User blocked from deleting other user's job")

        self.logout()


