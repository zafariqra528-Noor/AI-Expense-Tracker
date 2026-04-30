"""
Flask extensions initialization.
Centralized here to avoid circular imports.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

# Initialize extensions (no app binding yet)
db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()