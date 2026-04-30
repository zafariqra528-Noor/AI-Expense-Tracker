"""
Utility functions for the Expense Tracker application.
"""

import json
from datetime import datetime, date, timedelta
from calendar import monthrange
from collections import defaultdict

from src.models import Expense, Category
from src.extensions import db


def get_monthly_summary(year: int = None, month: int = None) -> dict:
    """
    Get spending summary for a specific month.
    """
    from sqlalchemy import extract
    if year is None or month is None:
        now = datetime.now()
        year = now.year
        month = now.month
    
    # FIX: Use extract() for SQLAlchemy 2.0
    expenses = Expense.query.filter(
        extract('year', Expense.date) == year,
        extract('month', Expense.date) == month
    ).all()
    
    total = sum(e.amount for e in expenses)
    count = len(expenses)
    from calendar import monthrange
    days = monthrange(year, month)[1]
    daily_avg = total / days if days > 0 else 0
    
    # Category breakdown
    category_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in expenses:
        if e.category:
            cat_name = e.category.name
            category_data[cat_name]['total'] += e.amount
            category_data[cat_name]['count'] += 1
    
    return {
        'year': year,
        'month': month,
        'month_name': datetime(year, month, 1).strftime('%B'),
        'total': round(total, 2),
        'count': count,
        'daily_average': round(daily_avg, 2),
        'category_breakdown': dict(category_data)
    }


def get_yearly_summary(year: int = None) -> dict:
    """Get spending summary for a full year."""
    from sqlalchemy import extract
    if year is None:
        year = datetime.now().year
    
    expenses = Expense.query.filter(
        extract('year', Expense.date) == year
    ).all()
    
    total = sum(e.amount for e in expenses)
    
    # Monthly breakdown
    monthly_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for e in expenses:
        key = e.date.month
        monthly_data[key]['total'] += e.amount
        monthly_data[key]['count'] += 1
    
    return {
        'year': year,
        'total': round(total, 2),
        'count': len(expenses),
        'monthly_breakdown': {k: {
            'total': round(v['total'], 2),
            'count': v['count']
        } for k, v in monthly_data.items()}
    }


def get_category_colors() -> dict:
    """Get color mapping for all categories."""
    categories = Category.query.all()
    return {cat.name: cat.color for cat in categories}


def format_currency(amount: float) -> str:
    """Format amount as currency string."""
    return f"${amount:,.2f}"


def get_spending_trend(days: int = 30) -> list:
    """
    Get daily spending trend for the last N days.
    
    Returns:
        List of dictionaries with date and amount
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    expenses = Expense.query.filter(
        Expense.date >= start_date,
        Expense.date <= end_date
    ).order_by(Expense.date).all()
    
    # Group by date
    daily = defaultdict(float)
    current = start_date
    while current <= end_date:
        daily[current] = 0
        current += timedelta(days=1)
    
    for e in expenses:
        daily[e.date] += e.amount
    
    return [
        {
            'date': d.isoformat(),
            'amount': round(a, 2),
            'day_name': d.strftime('%a')
        }
        for d, a in sorted(daily.items())
    ]