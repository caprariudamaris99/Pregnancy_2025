from flask import Flask, request, render_template, url_for
from .config import Config
from .extensions import db, migrate, babel, login_manager
from .models import User, Appointment
import logging
from logging.handlers import RotatingFileHandler
from werkzeug.routing import BuildError
import os
from datetime import datetime
from flask_login import current_user


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Inițializează extensiile
    db.init_app(app)
    migrate.init_app(app, db)
    babel.init_app(
        app,
        locale_selector=lambda: request.accept_languages.best_match(
            app.config.get("LANGUAGES", ["ro", "en"])
        )
    )
    from . import models

    @app.context_processor
    def utility_processor():
        def has_endpoint(name):
            try:
                url_for(name)
                return True
            except BuildError:
                return False
        return dict(has_endpoint=has_endpoint)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"  # redirect la login dacă nu e autentificat

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Import blueprints
    from .auth import auth_bp
    from .dashboard import dashboard_bp
    from .informatii import informatii_bp
    from .export import export_bp

    # Înregistrare blueprint-uri
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(informatii_bp, url_prefix="/informatii")
    app.register_blueprint(export_bp, url_prefix="/export")

        # Logging în producție
    if not app.debug and not app.testing:
        log_dir = os.path.join(app.root_path, '..', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=1_000_000, backupCount=3, encoding='utf-8'
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Aplicația a pornit')

        # --- Error handlers ---
    @app.errorhandler(404)
    def page_not_found(e):
        # poți loga aici dacă vrei: app.logger.warning(f"404: {request.path}")
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        # IMPORTANT: dacă vrei să vezi traceback-ul real în dev, setează DEBUG=True
        # Log exemplu:
        app.logger.exception("Eroare internă a serverului")
        return render_template("errors/500.html"), 500

    @app.context_processor
    def inject_next_appt():
        appt = None
        try:
            if current_user.is_authenticated:
                # dacă ai trecut la start_at; dacă folosești încă `when`, schimbă numele câmpului
                q = Appointment.query.filter(
                    Appointment.user_id == current_user.id
                )
                # preferăm programările viitoare dacă ai coloana start_at
                if hasattr(Appointment, "start_at"):
                    q = q.filter(Appointment.start_at >= datetime.now()).order_by(Appointment.start_at.asc())
                else:
                    q = q.filter(Appointment.when >= datetime.now()).order_by(Appointment.when.asc())
                appt = q.first()
        except Exception:
            appt = None
        return dict(appt=appt)

    return app
