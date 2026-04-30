"""
Application factory for the Expense Tracker.
"""

from flask import Flask
from config import config
from src.extensions import db, migrate, csrf


def create_app(config_name='default'):
    """
    Application factory pattern.
    
    Args:
        config_name: Configuration to use (development, production, testing)
    
    Returns:
        Configured Flask application instance
    """
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static'
    )
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    # Register blueprints
    from src.routes import main_bp
    app.register_blueprint(main_bp)
    
    # Create database tables and seed default data
    with app.app_context():
        db.create_all()
        _seed_default_categories()
    
    return app


def _seed_default_categories():
    """Seed default categories if they don't exist."""
    from src.models import Category
    
    default_categories = [
        'Food & Dining', 'Transportation', 'Shopping', 'Entertainment',
        'Bills & Utilities', 'Healthcare', 'Education', 'Travel',
        'Groceries', 'Rent & Housing', 'Insurance', 'Savings & Investments',
        'Personal Care', 'Gifts & Donations', 'Miscellaneous'
    ]
    
    for cat_name in default_categories:
        existing = Category.query.filter_by(name=cat_name).first()
        if not existing:
            category = Category(name=cat_name)
            db.session.add(category)
    
    db.session.commit()