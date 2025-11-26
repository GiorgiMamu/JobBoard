import logging
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request
from flask import abort, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required
from flask_login import current_user
from flask_wtf import CSRFProtect
from werkzeug.utils import secure_filename
import requests
from PIL import Image

from db import db, init_db
from models import User, Job
from forms import (RegistrationForm, LoginForm, JobForm, EditProfileForm, ChangePasswordForm)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ef88d6709556c6dcfc0c0756fa858419bf9eccaa75307a72e5091e24949ae9d6'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///jobboard.db'

app.config['UPLOAD_FOLDER'] = 'static/uploads'
csrf = CSRFProtect(app)

init_db(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'



app_logger = logging.getLogger('app_logger')
app_logger.setLevel(logging.INFO)
app_handler = logging.FileHandler('logs/app.log')
app_handler.setFormatter(logging.Formatter(
    '%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))
app_logger.addHandler(app_handler)


#how to load user from database using ID
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def save_picture(form_picture):
    filename = secure_filename(form_picture.filename)
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    name, ext = filename.rsplit('.', 1)
    filename = f"{name}_{timestamp}.{ext}"
    filepath = f"{app.config['UPLOAD_FOLDER']}/{filename}"
    output_size = (200, 200)
    img = Image.open(form_picture)
    img.thumbnail(output_size)
    img.save(filepath)

    return filename


def get_exchange_rate(base, target):
    try:
        response = requests.get(
            f'https://api.exchangerate-api.com/v4/latest/{base}',
            timeout=5
        )
        data = response.json()
        if target in data['rates']:
            return data['rates'][target]
    except Exception as e:
        app_logger.error(f"Currency API Error: Failed to fetch {base} to {target}")
    return None


@app.route('/')
@app.route('/jobs')
def index():
    # get the page and category query parameter from url, default page=1, category=None
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', None)

    # select all jobs
    query = Job.query

    if category:
        query = query.filter_by(category=category)

    # error_out so it does not return 404 error when page is empty
    jobs = query.order_by(Job.created_at.desc()).paginate(
        page=page, per_page=12, error_out=False
    )

    categories = ['IT', 'Design', 'Marketing', 'Sales', 'Finance', 'HR',
                  'Other']

    # x = 1 / 0   # to cause 500 error, set debug=False

    return render_template('index.html', jobs=jobs, categories=categories,
                           selected_category=category)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(name=form.name.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        app_logger.info(f"NEW USER REGISTERED: {user.email} | Name: {user.name}")
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            app_logger.info(f"SUCCESSFUL LOGIN: {user.email} | Name: {user.name}")
            flash('Login successful!', 'success')
            return  redirect(url_for('index'))
        else:
            app_logger.warning(f"FAILED LOGIN ATTEMPT: {form.email.data} | Invalid credentials")
            flash('Invalid email or password', 'error')

    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    app_logger.info(f"USER LOGGED OUT: {current_user.email} | Name: {current_user.name}")
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))


@app.route('/add_job', methods=['GET', 'POST'])
@login_required
def add_job():
    form = JobForm()
    if form.validate_on_submit():
        job = Job(
            title=form.title.data,
            short_description=form.short_description.data,
            long_description=form.long_description.data,
            company=form.company.data,
            salary_min=form.salary_min.data,
            salary_max=form.salary_max.data,
            currency=form.currency.data,
            location=form.location.data,
            category=form.category.data,
            author_id=current_user.id
        )
        db.session.add(job)
        db.session.commit()

        app_logger.info(f"JOB ADDED: '{job.title}' | Company: {job.company} | Category: {job.category} | By: {current_user.email}")
        flash('Job posted successfully!', 'success')
        return redirect(url_for('index'))

    return render_template('add_job.html', form=form)


@app.route('/job/<int:job_id>')
def job_detail(job_id):
    job = db.session.get(Job, job_id)
    if not job:
        abort(404)

    converted_salary = None
    target_currency = request.args.get('currency')

    if target_currency and target_currency != job.currency:
        rate = get_exchange_rate(job.currency, target_currency)
        if rate:
            converted_salary = {
                'min': job.salary_min * rate,
                'max': job.salary_max * rate,
                'currency': target_currency,
                'rate': rate
            }

    return render_template('job_detail.html', job=job, converted_salary=converted_salary)

@app.route('/job/<int:job_id>/convert')
def job_detail_convert(job_id):
    return redirect(url_for('job_detail', job_id=job_id,
                           currency=request.args.get('currency')))

@app.route('/job/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_job(job_id):
    job = Job.query.get_or_404(job_id)

    if job.author_id != current_user.id:
        abort(403)

    form = JobForm()
    if form.validate_on_submit():
        old_title = job.title
        job.title = form.title.data
        job.short_description = form.short_description.data
        job.long_description = form.long_description.data
        job.company = form.company.data
        job.salary_min = form.salary_min.data
        job.salary_max = form.salary_max.data
        job.currency = form.currency.data
        job.location = form.location.data
        job.category = form.category.data
        job.updated_at = datetime.utcnow()
        db.session.commit()

        app_logger.info(f"JOB UPDATED: '{old_title}' -> '{job.title}' | Company: {job.company} | By: {current_user.email}")
        flash('Job updated successfully!', 'success')
        return redirect(url_for('job_detail', job_id=job.id))

    elif request.method == 'GET':
        form.title.data = job.title
        form.short_description.data = job.short_description
        form.long_description.data = job.long_description
        form.company.data = job.company
        form.salary_min.data = job.salary_min
        form.salary_max.data = job.salary_max
        form.currency.data = job.currency
        form.location.data = job.location
        form.category.data = job.category

    return render_template('edit_job.html', form=form, job=job)


@app.route('/job/<int:job_id>/delete', methods=['POST'])
@login_required
def delete_job(job_id):
    job = Job.query.get_or_404(job_id)

    if job.author_id != current_user.id:
        abort(403)

    job_title = job.title
    job_company = job.company
    app_logger.info(f"JOB DELETED: '{job_title}' | Company: {job_company} | By: {current_user.email}")
    db.session.delete(job)
    db.session.commit()

    flash('Job deleted successfully!', 'success')
    return redirect(url_for('index'))


@app.route('/profile')
@login_required
def profile():
    jobs = Job.query.filter_by(author_id=current_user.id).order_by(Job.created_at.desc()).all()
    return render_template('profile.html', user=current_user, jobs=jobs)


@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm(original_email=current_user.email)

    if form.validate_on_submit():
        if current_user.check_password(form.password.data):
            old_email = current_user.email
            current_user.name = form.name.data
            current_user.email = form.email.data

            if form.profile_image.data:
                picture_file = save_picture(form.profile_image.data)
                current_user.profile_image = picture_file

            db.session.commit()
            app_logger.info(f"PROFILE UPDATED: {old_email} -> {current_user.email} | Name: {current_user.name}")
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))
        else:
            flash('Incorrect password. Profile not updated.', 'error')

    elif request.method == 'GET':
        form.name.data = current_user.name
        form.email.data = current_user.email

    return render_template('edit_profile.html', form=form)


@app.route('/profile/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()

    if form.validate_on_submit():
        if current_user.check_password(form.current_password.data):
            current_user.set_password(form.new_password.data)
            db.session.commit()
            app_logger.info(f"PASSWORD CHANGED: {current_user.email} | Name: {current_user.name}")
            flash('Password changed successfully!', 'success')
            return redirect(url_for('profile'))
        else:
            flash('Current password is incorrect.', 'error')

    return render_template('change_password.html', form=form)


@app.route('/user/<int:user_id>')
def user_jobs(user_id):
    user = User.query.get_or_404(user_id)
    jobs = Job.query.filter_by(author_id=user_id).order_by(
        Job.created_at.desc()).all()
    return render_template('user_jobs.html', user=user, jobs=jobs)





@app.route('/api/external-jobs')
def api_external_jobs():
    try:
        search = request.args.get('search', 'developer')
        location = request.args.get('location', 'us')

        response = requests.get(
            f'https://api.adzuna.com/v1/api/jobs/{location}/search/1',
            params={
                'app_id': '39e5dafb',
                'app_key': 'a7da9a8843348504f5c4c2b88db88d26',
                'results_per_page': 10,
                'what': search,
                'content-type': 'application/json'
            },
            timeout=10
        )

        if response.status_code != 200:
            app_logger.error(f"External Jobs API Error: Status code {response.status_code}")
            return render_template('api_jobs.html', jobs=None, error="Failed to fetch jobs")

        data = response.json()
        jobs = []

        if 'results' in data:
            for job in data['results']:
                jobs.append({
                    'title': job.get('title', 'N/A'),
                    'company': job.get('company', {}).get('display_name', 'N/A'),
                    'location': job.get('location', {}).get('display_name', 'N/A'),
                    'description': job.get('description', 'N/A')[:300] + '...',
                    'salary_min': job.get('salary_min', 'N/A'),
                    'salary_max': job.get('salary_max', 'N/A'),
                    'url': job.get('redirect_url', '#')
                })
            app_logger.info(f"External Jobs API: Successfully fetched {len(jobs)} jobs for '{search}'")

        return render_template('api_jobs.html', jobs=jobs, search_term=search, error=None)

    except requests.exceptions.Timeout:
        app_logger.error("External Jobs API Error: Request timeout")
        return render_template('api_jobs.html', jobs=None, error="Request timeout. Please try again.")
    except requests.exceptions.RequestException as e:
        app_logger.error(f"External Jobs API Error: {str(e)}")
        return render_template('api_jobs.html', jobs=None, error="Failed to connect to external API")
    except Exception as e:
        app_logger.error(f"External Jobs API Error: Unexpected error - {str(e)}")
        return render_template('api_jobs.html', jobs=None, error="An unexpected error occurred")


@app.errorhandler(404)
def error_404(error):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def error_500(error):
    app_logger.error(f"SERVER ERROR 500: {str(error)}")
    return render_template('errors/500.html'), 500



if __name__ == '__main__':
    app.run(debug=True)