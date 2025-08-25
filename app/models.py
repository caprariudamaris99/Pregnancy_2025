from .extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import date

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(120), nullable=True)

        # 🆕 Data ultimei menstruații
    data_dum = db.Column(db.Date, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"

class PersonalData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    full_name = db.Column(db.String(100))
    birth_date = db.Column(db.Date)
    last_menstrual_date = db.Column(db.Date)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.String(200))
    rh = db.Column(db.String(10))
    medical_history = db.Column(db.Text)

    user = db.relationship("User", backref="personal_data", uselist=False)

class Measurement(db.Model):
    __tablename__ = "measurement"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    date = db.Column(db.Date, nullable=False, default=date.today)
    weight = db.Column(db.Float)               # kg
    systolic = db.Column(db.Integer)           # mmHg
    diastolic = db.Column(db.Integer)          # mmHg
    glucose = db.Column(db.Float)              # mg/dL sau mmol/L (notează în UI)
    notes = db.Column(db.Text)

    user = db.relationship("User", backref=db.backref("measurements", lazy=True))

    def __repr__(self):
        return f"<Measurement {self.id} {self.date}>"

class Appointment(db.Model):
    __tablename__ = "appointment"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    when = db.Column(db.DateTime, nullable=False)         # data+ora programării
    kind = db.Column(db.String(120), nullable=False)      # ex: Control trimestrul 2
    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime)
    location = db.Column(db.String(200))
    notes = db.Column(db.Text)

    @property
    def date(self):
        """Compat: permite appt.date în template-uri vechi."""
        return self.start_at or getattr(self, "when", None)

    user = db.relationship("User", backref=db.backref("appointments", lazy=True))
