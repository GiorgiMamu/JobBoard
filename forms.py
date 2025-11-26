from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, TextAreaField
from wtforms import SelectField, FloatField
from wtforms.validators import DataRequired, Email, EqualTo, Length
from wtforms.validators import ValidationError, NumberRange
from models import User


class RegistrationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(),Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(),Email()])
    password = PasswordField('Password', validators=[DataRequired(),Length(min=6)])
    repeat_password = PasswordField(
        'Repeat Password', validators=[DataRequired(),EqualTo('password',message='Passwords must match')])
    submit = SubmitField('Register')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(),Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class JobForm(FlaskForm):
    title = StringField('Job Title', validators=[DataRequired(),Length(min=5, max=200)])
    short_description = StringField('Short Description', validators=[DataRequired(),Length(min=10, max=500)])
    long_description = TextAreaField('Full Description', validators=[DataRequired(),Length(min=50)])
    company = StringField('Company', validators=[DataRequired(),Length(min=2, max=200)])
    salary_min = FloatField('Minimum Salary', validators=[DataRequired(),NumberRange(min=0)])
    salary_max = FloatField('Maximum Salary', validators=[DataRequired(),NumberRange(min=0) ])
    currency = SelectField('Currency', choices=[('USD', 'USD'),('EUR', 'EUR'),('GBP', 'GBP'),('GEL', 'GEL')],
                           validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired(),Length(min=2, max=200)])
    category = SelectField('Category', choices=[
        ('IT', 'IT'),
        ('Design', 'Design'),
        ('Marketing', 'Marketing'),
        ('Sales', 'Sales'),
        ('Finance', 'Finance'),
        ('HR', 'HR'),
        ('Other', 'Other')
    ], validators=[DataRequired()])
    submit = SubmitField('Post Job')

    def validate_salary_max(self, salary_max):
        if salary_max.data < self.salary_min.data:
            raise ValidationError('Maximum salary must be greater than or equal to minimum salary')

class EditProfileForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(),Length(min=2, max=100)])
    email = StringField('Email', validators=[ DataRequired(),Email()])
    profile_image = FileField('Profile Image', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    password = PasswordField('Current Password', validators=[DataRequired()])
    submit = SubmitField('Update Profile')

    # users can keep their current email without triggering "email already exists"
    def __init__(self, original_email, *args, **kwargs):
        super(EditProfileForm, self).__init__(*args, **kwargs)
        self.original_email = original_email

    def validate_email(self, email):
        if email.data != self.original_email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Email already registered')


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(),Length(min=6)])
    confirm_password = PasswordField(
        'Confirm New Password', validators=[ DataRequired(),
                                             EqualTo('new_password', message='Passwords must match')])
    submit = SubmitField('Change Password')