from flask import Blueprint

informatii_bp = Blueprint("informatii", __name__)
from . import routes
