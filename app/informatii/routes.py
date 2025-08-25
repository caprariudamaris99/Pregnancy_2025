from flask import request, render_template, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from datetime import date, datetime
from . import informatii_bp
from .data.sfaturi import sfaturi_sarcina
from app.extensions import db
import os
from app.forms import AppointmentForm

@informatii_bp.route("/", methods=["GET", "POST"])
@login_required
def home():
    # 1) Salvează DUM
    if request.method == "POST":
        data_dum = request.form.get("data_dum")
        if data_dum:
            try:
                dum_date = datetime.strptime(data_dum, "%Y-%m-%d").date()
                current_user.data_dum = dum_date
                db.session.commit()
                flash("Data ultimei menstruații a fost salvată.", "success")
                return redirect(url_for("informatii.home"))
            except ValueError:
                flash("Format dată invalid.", "danger")

    # 2) Calculează săptămâna curentă (dacă există DUM)
    saptamana_curenta = None
    if getattr(current_user, "data_dum", None):
        days = (date.today() - current_user.data_dum).days
        saptamana_curenta = max(1, min(40, days // 7))

    # 3) Citește ?week= sau folosește săptămâna curentă
    selected_week = request.args.get("week", type=int) or saptamana_curenta
    if selected_week is not None and (selected_week < 1 or selected_week > 40):
        selected_week = None

    # 4) Itemul pentru săptămâna selectată
    item = sfaturi_sarcina.get(selected_week) if selected_week else None

    # 5) Imaginea pentru săptămâna selectată (week_01.png, week_02.png, …)
    img = None
    if selected_week:
        rel = f"images/bg/baby_weeks/week-{selected_week:02d}.png"  # ex: week_07.png
        abs_path = os.path.join(current_app.root_path, "static", rel)
        if os.path.exists(abs_path):
            img = url_for("static", filename=rel)
        else:
            # fallback (opțional): o imagine generică
            # img = url_for("static", filename="images/bg/baby_weeks/placeholder.png")
            img = None

    return render_template(
        "informatii/home.html",
        week=selected_week,
        item=item,
        img=img,
        sfaturi=sfaturi_sarcina if isinstance(sfaturi_sarcina, dict) else {},
        saptamana_curenta=saptamana_curenta,
        dum_salvata=getattr(current_user, 'data_dum', None)
    )
