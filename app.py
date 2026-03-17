from flask import Flask, render_template
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect # type: ignore
from models import db
from config import DevelopmentConfig

from ventas.routes import ventas
from reportes.routes import reportes

app = Flask(__name__)
app.config.from_object(DevelopmentConfig)

db.init_app(app)
migrate = Migrate(app, db)
csrf = CSRFProtect(app)

app.register_blueprint(ventas)
app.register_blueprint(reportes)

@app.errorhandler(404)
def page_not_found(e: Exception | None = None):
	return render_template("404.html"), 404

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)