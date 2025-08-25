from flask_wtf import FlaskForm
from wtforms import StringField, DateField, SelectField, TextAreaField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Parolă", validators=[DataRequired()])
    submit = SubmitField("Autentificare")

class RegisterForm(FlaskForm):
    name = StringField("Nume", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Parolă", validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField("Confirmă parola", validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField("Înregistrare")


