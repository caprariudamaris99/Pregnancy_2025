from io import BytesIO
from flask import send_file, flash, redirect, url_for, request
from flask_login import login_required, current_user
from . import export_bp
from app.models import Measurement, PersonalData, User
import pandas as pd
from fpdf import FPDF
from datetime import date, datetime

def _date_range_from_request():
    start_s = request.args.get("start")
    end_s = request.args.get("end")
    start = datetime.strptime(start_s, "%Y-%m-%d").date() if start_s else None
    end = datetime.strptime(end_s, "%Y-%m-%d").date() if end_s else None
    return start, end

def _query_measurements_filtered(user_id, start, end):
    q = Measurement.query.filter_by(user_id=user_id)
    if start:
        q = q.filter(Measurement.date >= start)
    if end:
        q = q.filter(Measurement.date <= end)
    return q.order_by(Measurement.date.asc(), Measurement.id.asc()).all()

@export_bp.route("/excel")
@login_required
def export_excel():
    start, end = _date_range_from_request()
    rows = _query_measurements_filtered(current_user.id, start, end)
    data = [{
        "Data": r.date.strftime("%Y-%m-%d"),
        "Greutate(kg)": r.weight,
        "TA_sistolica": r.systolic,
        "TA_diastolica": r.diastolic,
        "Glicemie": r.glucose,
        "Note": r.notes
    } for r in rows]

    df = pd.DataFrame(data)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Masurari")
    output.seek(0)

    filename = f"masurari_{date.today().isoformat()}.xlsx"
    return send_file(output, as_attachment=True, download_name=filename, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@export_bp.route("/pdf")
@login_required
def export_pdf():
    # date personale (opțional)
    pd_row = PersonalData.query.filter_by(user_id=current_user.id).first()
    rows = (Measurement.query
            .filter_by(user_id=current_user.id)
            .order_by(Measurement.date.asc(), Measurement.id.asc())
            .all())

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Raport masurari", ln=True)

    pdf.set_font("Arial", "", 11)
    if pd_row:
        pdf.cell(0, 8, f"Nume: {pd_row.full_name or '-'}", ln=True)
        pdf.cell(0, 8, f"DUM: {pd_row.last_menstrual_date or '-'}", ln=True)
    pdf.ln(4)

    # tabel simplu
    pdf.set_font("Arial", "B", 11)
    headers = ["Data", "Greutate", "TA", "Glicemie", "Note"]
    widths = [28, 28, 28, 28, 80]
    for h, w in zip(headers, widths):
        pdf.cell(w, 8, h, border=1)
    pdf.ln()

    pdf.set_font("Arial", "", 10)
    for r in rows:
        pdf.cell(widths[0], 8, r.date.strftime("%Y-%m-%d"), border=1)
        pdf.cell(widths[1], 8, f"{r.weight or '-'}", border=1)
        ta = "-"
        if r.systolic or r.diastolic:
            ta = f"{r.systolic or '?'} / {r.diastolic or '?'}"
        pdf.cell(widths[2], 8, ta, border=1)
        pdf.cell(widths[3], 8, f"{r.glucose or '-'}", border=1)
        # Notă: pentru texte lungi se poate folosi multi_cell; aici tăiem simplu
        txt = (r.notes or "")[:60]
        pdf.cell(widths[4], 8, txt, border=1)
        pdf.ln()

    output = BytesIO()
    pdf.output(output)
    output.seek(0)
    filename = f"raport_{date.today().isoformat()}.pdf"
    return send_file(output, as_attachment=True, download_name=filename, mimetype="application/pdf")
