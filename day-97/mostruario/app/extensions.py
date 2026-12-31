from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "web.login"
login_manager.login_message = "Entre na sua conta para continuar."
login_manager.login_message_category = "info"
