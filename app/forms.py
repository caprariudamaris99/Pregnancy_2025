from flask_wtf import FlaskForm
from wtforms import StringField, DateField, DecimalField, SelectField, TextAreaField, PasswordField, SubmitField, IntegerField, DateTimeLocalField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange

class PersonalDataForm(FlaskForm):
    full_name = StringField("Nume complet", validators=[DataRequired()])
    birth_date = DateField("Data nașterii", validators=[DataRequired()], format='%Y-%m-%d')
    last_menstrual_date = DateField("Data ultimei menstruații", validators=[DataRequired()], format='%Y-%m-%d')
    phone = StringField("Număr de telefon", validators=[Optional()])
    email = StringField("Email", validators=[Optional(), Email()])
    address = StringField("Adresă", validators=[Optional()])
    rh = SelectField("Rh", choices=[("pozitiv", "Pozitiv"), ("negativ", "Negativ")], validators=[Optional()])
    medical_history = TextAreaField("Istoric medical", validators=[Optional()])
    submit = SubmitField("Salvează")

class MeasurementForm(FlaskForm):
    date = DateField("Data", validators=[DataRequired()], format="%Y-%m-%d")
    weight = DecimalField("Greutate (kg)", places=1, rounding=None, validators=[Optional(), NumberRange(min=0, max=400)])
    systolic = IntegerField("TA Sistolica (mmHg)", validators=[Optional(), NumberRange(min=50, max=250)])
    diastolic = IntegerField("TA Diastolica (mmHg)", validators=[Optional(), NumberRange(min=30, max=200)])
    glucose = DecimalField("Glicemie", places=1, rounding=None, validators=[Optional(), NumberRange(min=0, max=1000)])
    notes = TextAreaField("Notițe", validators=[Optional()])
    submit = SubmitField("Salvează")

class AppointmentForm(FlaskForm):
    when = DateTimeLocalField("Data și ora", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    kind = StringField("Tip programare", validators=[DataRequired(), Length(max=120)])
    location = StringField("Locație", validators=[Optional(), Length(max=200)])
    notes = TextAreaField("Note", validators=[Optional()])
    submit = SubmitField("Salvează")
