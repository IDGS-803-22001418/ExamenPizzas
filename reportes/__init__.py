from flask import Blueprint

reportes = Blueprint('reportes', __name__, template_folder='templates', static_folder='static')