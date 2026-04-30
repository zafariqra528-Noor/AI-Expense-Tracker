"""
Database models for the Expense Tracker application.
"""

from datetime import datetime, date
from src.extensions import db


class Category(db.Model):
    """Expense category model."""
    
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), default='tag')
    color = db.Column(db.String(7), default='#6c757d')  # Hex color
    is_default = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    expenses = db.relationship('Expense', backref='category', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Category {self.name}>'
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon,
            'color': self.color,
            'is_default': self.is_default,
            'expense_count': len(self.expenses),
            'total_amount': sum(e.amount for e in self.expenses)
        }


class Expense(db.Model):
    """Expense record model."""
    
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    date = db.Column(db.Date, nullable=False, default=date.today)
    
    # Foreign keys
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    
    # AI suggestions tracking
    ai_suggested_category = db.Column(db.String(100), nullable=True)
    ai_confidence_score = db.Column(db.Float, nullable=True)
    user_modified_category = db.Column(db.Boolean, default=False)
    
    # Metadata
    payment_method = db.Column(db.String(50), default='Cash')  # Cash, Card, Digital Wallet, Bank Transfer
    is_recurring = db.Column(db.Boolean, default=False)
    tags = db.Column(db.String(500), nullable=True)  # Comma-separated tags
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Expense {self.title}: ${self.amount:.2f}>'
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'title': self.title,
            'amount': self.amount,
            'description': self.description,
            'date': self.date.isoformat(),
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'payment_method': self.payment_method,
            'is_recurring': self.is_recurring,
            'tags': self.tags,
            'ai_suggested_category': self.ai_suggested_category,
            'ai_confidence_score': self.ai_confidence_score,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @property
    def tags_list(self):
        """Return tags as a list."""
        if self.tags:
            return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
        return []


class MonthlyBudget(db.Model):
    """Monthly budget tracking."""
    
    __tablename__ = 'monthly_budgets'
    
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    total_budget = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Budget {self.year}-{self.month}: ${self.total_budget:.2f}>'
    
    @property
    def month_name(self):
        """Return month name."""
        import calendar
        return calendar.month_name[self.month]


class SpendingPattern(db.Model):
    """Store AI-detected spending patterns for insights."""
    
    __tablename__ = 'spending_patterns'
    
    id = db.Column(db.Integer, primary_key=True)
    pattern_type = db.Column(db.String(50), nullable=False)  # 'trend', 'anomaly', 'prediction'
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20), default='info')  # info, warning, critical
    value = db.Column(db.Float, nullable=True)
    period_start = db.Column(db.Date, nullable=True)
    period_end = db.Column(db.Date, nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Pattern {self.pattern_type}: {self.description[:50]}...>'