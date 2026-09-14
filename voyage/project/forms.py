from flask_wtf import FlaskForm
from flask_wtf.file import FileField,FileAllowed
from wtforms import BooleanField, StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email,Length

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(),Email()])
    password=PasswordField('Password',validators=[DataRequired()])
    # cookie
    Submit= SubmitField('Login')