from flask import render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from . import dashboard_bp
from app.forms import PersonalDataForm, MeasurementForm, AppointmentForm
from app.models import Measurement, Appointment
from ..extensions import db
from ..models import PersonalData, Appointment
from datetime import datetime, date, timedelta
from app.extensions import db
from io import BytesIO

def _ics_escape(text):
    """Escape pentru câmpurile text din fișiere .ics (calendar)."""
    if not text:
        return ""
    return (
        text.replace("\\", "\\\\")
            .replace(";", "\\;")
            .replace(",", "\\,")
            .replace("\n", "\\n")
    )


@dashboard_bp.route("/date-personale", methods=["GET", "POST"])
@login_required
def personal_data():
    form = PersonalDataForm()
    existing_data = PersonalData.query.filter_by(user_id=current_user.id).first()

    if form.validate_on_submit():
        if existing_data:
            db.session.delete(existing_data)

        data = PersonalData(
            user_id=current_user.id,
            full_name=form.full_name.data,
            birth_date=form.birth_date.data,
            last_menstrual_date=form.last_menstrual_date.data,
            phone=form.phone.data,
            email=form.email.data,
            address=form.address.data,
            rh=form.rh.data,
            medical_history=form.medical_history.data
        )
        db.session.add(data)
        db.session.commit()
        flash("Datele personale au fost salvate cu succes!", "success")
        return redirect(url_for("dashboard.dashboard_home"))

    if existing_data:
        form.full_name.data = existing_data.full_name
        form.birth_date.data = existing_data.birth_date
        form.last_menstrual_date.data = existing_data.last_menstrual_date
        form.phone.data = existing_data.phone
        form.email.data = existing_data.email
        form.address.data = existing_data.address
        form.rh.data = existing_data.rh
        form.medical_history.data = existing_data.medical_history

    return render_template("dashboard/personal_data.html", form=form)

@dashboard_bp.route("/measurements", methods=["GET"])
@login_required
def measurements_list():
    items = (Measurement.query
             .filter_by(user_id=current_user.id)
             .order_by(Measurement.date.desc(), Measurement.id.desc())
             .all())
    return render_template("dashboard/measurements_list.html", items=items)

@dashboard_bp.route("/measurements/new", methods=["GET", "POST"])
@login_required
def measurements_new():
    form = MeasurementForm()
    if form.validate_on_submit():
        m = Measurement(
            user_id=current_user.id,
            date=form.date.data,
            weight=float(form.weight.data) if form.weight.data is not None else None,
            systolic=form.systolic.data,
            diastolic=form.diastolic.data,
            glucose=float(form.glucose.data) if form.glucose.data is not None else None,
            notes=form.notes.data,
        )
        db.session.add(m)
        db.session.commit()
        flash("Măsurare adăugată.", "success")
        return redirect(url_for("dashboard.measurements_list"))
    # precompletează data cu azi
    if request.method == "GET" and not form.date.data:
        form.date.data = datetime.today().date()
    return render_template("dashboard/measurement_form.html", form=form, title="Adaugă măsurare")

@dashboard_bp.route("/measurements/<int:mid>/edit", methods=["GET", "POST"])
@login_required
def measurements_edit(mid):
    m = Measurement.query.filter_by(id=mid, user_id=current_user.id).first_or_404()
    form = MeasurementForm(obj=m)
    if form.validate_on_submit():
        m.date = form.date.data
        m.weight = float(form.weight.data) if form.weight.data is not None else None
        m.systolic = form.systolic.data
        m.diastolic = form.diastolic.data
        m.glucose = float(form.glucose.data) if form.glucose.data is not None else None
        m.notes = form.notes.data
        db.session.commit()
        flash("Măsurare actualizată.", "success")
        return redirect(url_for("dashboard.measurements_list"))
    return render_template("dashboard/measurement_form.html", form=form, title="Editează măsurare")

@dashboard_bp.route("/measurements/<int:mid>/delete", methods=["POST"])
@login_required
def measurements_delete(mid):
    m = Measurement.query.filter_by(id=mid, user_id=current_user.id).first_or_404()
    db.session.delete(m)
    db.session.commit()
    flash("Măsurare ștearsă.", "info")
    return redirect(url_for("dashboard.measurements_list"))

# Endpoint JSON pentru Chart.js (doar ultimele N măsurări)
@dashboard_bp.route("/measurements.json")
@login_required
def measurements_json():
    N = int(request.args.get("limit", 30))
    rows = (Measurement.query
            .filter_by(user_id=current_user.id)
            .order_by(Measurement.date.asc(), Measurement.id.asc())
            .all())
    # ultimile N după ordonare crescătoare => ia din coadă
    rows = rows[-N:]
    data = {
        "labels": [r.date.strftime("%Y-%m-%d") for r in rows],
        "weight": [r.weight for r in rows],
        "systolic": [r.systolic for r in rows],
        "diastolic": [r.diastolic for r in rows],
        "glucose": [r.glucose for r in rows],
    }
    return jsonify(data)

@dashboard_bp.route("/")
@login_required
def dashboard_home():
    # Săptămâna curentă
    bg_url = url_for('static', filename='images/bg/pregnancy_bg.png')

    baby_img = None
    info_url = None
    saptamana_curenta = None
    if getattr(current_user, "data_dum", None):
        days = (date.today() - current_user.data_dum).days
        saptamana_curenta = max(1, min(40, days // 7))

    # Poza bebelușului pentru săptămâna curentă (fallback la placeholder)
    if saptamana_curenta:
        baby_img = url_for('static', filename=f'images/bg/baby_weeks/week-{saptamana_curenta:02d}.png')
        info_url = url_for('informatii.home', week=saptamana_curenta)

    else:
        baby_image_url = url_for("static", filename="images/baby_weeks/week-placeholder.png")

    # Link spre informațiile săptămânii curente
    # (ex. /informatii/?w=12 – și în pagina de informații citești query-ul)
    info_link = url_for("informatii.home", w=saptamana_curenta) if saptamana_curenta else url_for("informatii.home")

    # Următoarea programare
    next_appt = (
        Appointment.query
        .filter(Appointment.user_id == current_user.id, Appointment.start_at >= datetime.now())
        .order_by(Appointment.start_at.asc())
        .first()
    )

    return render_template(
        "dashboard/home.html",
        saptamana_curenta=saptamana_curenta,
        bg_url=bg_url,
        baby_img=baby_img,
        info_url=info_url,
        next_appt=next_appt,
    )

@dashboard_bp.route("/appointments")
@login_required
def appointments_list():
    items = (Appointment.query
             .filter_by(user_id=current_user.id)
             .order_by(Appointment.start_at.asc())
             .all())
    return render_template("dashboard/appointments_list.html", items=items)


@dashboard_bp.route("/appointments/new", methods=["GET", "POST"])
@login_required
def appointments_new():
    form = AppointmentForm()

    if form.validate_on_submit():
        start_at = form.when.data

        # citim câmpul HTML "duration_min" din template
        try:
            duration_min = int(request.form.get("duration_min") or 60)
        except ValueError:
            duration_min = 60

        end_at = start_at + timedelta(minutes=duration_min)

        appt = Appointment(
            user_id=current_user.id,
            kind=form.kind.data or "Programare",
            location=form.location.data,
            notes=form.notes.data,
            start_at=start_at,
            end_at=end_at,
        )

        # dacă modelul încă are coloana veche `when`, sincronizează
        if hasattr(appt, "when"):
            appt.when = start_at

        db.session.add(appt)
        db.session.commit()
        flash("Programarea a fost creată.", "success")
        return redirect(url_for("dashboard.appointments_list"))

    return render_template(
        "dashboard/appointment_form.html", title="Adaugă programare", form=form)


@dashboard_bp.route("/appointments/<int:aid>/edit", methods=["GET", "POST"])
@login_required
def appointments_edit(aid):
    appt = Appointment.query.get_or_404(aid)
    form = AppointmentForm(obj=appt)

    if form.validate_on_submit():
        start_at = form.when.data
        try:
            duration_min = int(request.form.get("duration_min") or 60)
        except ValueError:
            duration_min = 60

        appt.start_at = start_at
        appt.end_at = start_at + timedelta(minutes=duration_min)
        appt.kind = form.kind.data
        appt.location = form.location.data
        appt.notes = form.notes.data

        if hasattr(appt, "when"):
            appt.when = start_at

        db.session.commit()
        flash("Programarea a fost actualizată.", "success")
        return redirect(url_for("dashboard.appointments_list"))

    return render_template(
        "dashboard/appointment_form.html", title="Editează programare", form=form
    )

@dashboard_bp.post("/appointments/<int:aid>/delete")
@login_required
def appointments_delete(aid):
    appt = Appointment.query.filter_by(id=aid, user_id=current_user.id).first_or_404()
    db.session.delete(appt)
    db.session.commit()
    flash("Programarea a fost ștearsă.", "success")
    return redirect(url_for("dashboard.appointments_list"))

@dashboard_bp.route("/appointments/<int:aid>/ics")
@login_required
def appointment_ics(aid):
    a = Appointment.query.filter_by(id=aid, user_id=current_user.id).first_or_404()
    dtstart = a.when.strftime("%Y%m%dT%H%M%S")
    dtend = (a.when + timedelta(hours=1)).strftime("%Y%m%dT%H%M%S")  # durată implicită 1h
    summary = _ics_escape(a.kind)
    location = _ics_escape(a.location or "")
    description = _ics_escape(a.notes or "")

    ics = (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//GravideApp//Appointments//RO\r\n"
        "CALSCALE:GREGORIAN\r\n"
        "METHOD:PUBLISH\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:appt-{a.id}@gravideapp\r\n"
        f"DTSTAMP:{a.when.strftime('%Y%m%dT%H%M%S')}\r\n"
        f"DTSTART:{dtstart}\r\n"
        f"DTEND:{dtend}\r\n"
        f"SUMMARY:{summary}\r\n"
        f"LOCATION:{location}\r\n"
        f"DESCRIPTION:{description}\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )

    buf = BytesIO(ics.encode("utf-8"))
    buf.seek(0)
    return send_file(buf, as_attachment=True,
                     download_name=f"programare_{a.when.strftime('%Y%m%d_%H%M')}.ics",
                     mimetype="text/calendar")

@dashboard_bp.route("/appointments/ics")
@login_required
def appointments_ics_all():
    items = (Appointment.query
             .filter_by(user_id=current_user.id)
             .order_by(Appointment.start_at.asc())
             .all())

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GravideApp//Appointments//RO",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    for a in items:
        dtstart = a.when.strftime("%Y%m%dT%H%M%S")
        dtend = (a.when + timedelta(hours=1)).strftime("%Y%m%dT%H%M%S")
        lines += [
            "BEGIN:VEVENT",
            f"UID:appt-{a.id}@gravideapp",
            f"DTSTAMP:{a.when.strftime('%Y%m%dT%H%M%S')}",
            f"DTSTART:{dtstart}",
            f"DTEND:{dtend}",
            f"SUMMARY:{_ics_escape(a.kind)}",
            f"LOCATION:{_ics_escape(a.location or '')}",
            f"DESCRIPTION:{_ics_escape(a.notes or '')}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    ics = "\r\n".join(lines) + "\r\n"

    buf = BytesIO(ics.encode("utf-8")); buf.seek(0)
    return send_file(buf, as_attachment=True,
                     download_name="programari.ics",
                     mimetype="text/calendar")
