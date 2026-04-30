"""
Flask routes for the Expense Tracker application.
"""

from datetime import datetime, date
from calendar import monthrange

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify

from src.extensions import db
from src.models import Expense, Category, MonthlyBudget
from src.forms import ExpenseForm, CategoryForm, FilterForm
from src.ai_engine import ai_categorizer, insights_engine
from src.utils import (
    get_monthly_summary, get_yearly_summary, get_category_colors,
    format_currency, get_spending_trend
)

main_bp = Blueprint('main', __name__)


# =============================================================================
# HOME / DASHBOARD
# =============================================================================

@main_bp.route('/')
def index():
    """Dashboard home page."""
    now = datetime.now()
    year = now.year
    month = now.month
    
    # Current month summary
    current_summary = get_monthly_summary(year, month)
    
    # Previous month for comparison
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    prev_summary = get_monthly_summary(prev_year, prev_month)
    
    # Recent expenses (last 10)
    recent_expenses = Expense.query.order_by(Expense.date.desc()).limit(10).all()
    
    # Category distribution for chart
    categories = Category.query.all()
    category_data = []
    for cat in categories:
        cat_total = sum(e.amount for e in cat.expenses if e.date.year == year and e.date.month == month)
        if cat_total > 0:
            category_data.append({
                'name': cat.name,
                'amount': round(cat_total, 2),
                'color': cat.color
            })
    
    # Monthly trend (last 6 months)
    monthly_trend = []
    for i in range(5, -1, -1):
        m = month - i
        y = year
        if m <= 0:
            m += 12
            y -= 1
        summary = get_monthly_summary(y, m)
        monthly_trend.append({
            'month': summary['month_name'][:3],
            'amount': summary['total']
        })
    
    # Daily spending trend (last 14 days)
    daily_trend = get_spending_trend(14)
    
    # AI Insights preview (top 3)
    ai_insights = insights_engine.generate_monthly_insights(year, month)[:3]
    
    # Spending prediction
    prediction = insights_engine.predict_monthly_spending(year, month)
    
    # Total all-time spending
    total_all_time = db.session.query(db.func.sum(Expense.amount)).scalar() or 0
    
    # Total expenses count
    total_count = Expense.query.count()
    
    return render_template(
        'index.html',
        current_summary=current_summary,
        prev_summary=prev_summary,
        recent_expenses=recent_expenses,
        category_data=category_data,
        monthly_trend=monthly_trend,
        daily_trend=daily_trend,
        ai_insights=ai_insights,
        prediction=prediction,
        total_all_time=round(total_all_time, 2),
        total_count=total_count,
        format_currency=format_currency,
        now=now
    )


# =============================================================================
# ADD EXPENSE
# =============================================================================

@main_bp.route('/add', methods=['GET', 'POST'])
def add_expense():
    """Add a new expense."""
    form = ExpenseForm()
    
    # Populate category choices
    categories = Category.query.order_by(Category.name).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        expense = Expense(
            title=form.title.data,
            amount=form.amount.data,
            description=form.description.data,
            category_id=form.category_id.data,
            date=form.date.data,
            payment_method=form.payment_method.data,
            is_recurring=form.is_recurring.data,
            tags=form.tags.data
        )
        
        db.session.add(expense)
        db.session.commit()
        
        flash(f'Expense "{expense.title}" added successfully!', 'success')
        return redirect(url_for('main.view_expenses'))
    
    return render_template('add_expense.html', form=form, title='Add Expense')


# =============================================================================
# AI SUGGESTION API
# =============================================================================

@main_bp.route('/api/ai-suggest', methods=['POST'])
def ai_suggest():
    """AI endpoint to suggest category for an expense."""
    data = request.get_json()
    
    title = data.get('title', '')
    description = data.get('description', '')
    amount = float(data.get('amount', 0))
    
    # Get AI prediction
    predicted_category, confidence = ai_categorizer.predict_category(
        title, description, amount
    )
    
    # Find category ID
    category = Category.query.filter_by(name=predicted_category).first()
    category_id = category.id if category else None
    
    # Get suggested tags
    suggested_tags = ai_categorizer.suggest_tags(title, description)
    
    # Detect payment method
    suggested_payment = ai_categorizer.detect_payment_method(description)
    
    return jsonify({
        'success': True,
        'category_id': category_id,
        'category_name': predicted_category,
        'confidence': confidence,
        'suggested_tags': suggested_tags,
        'suggested_payment': suggested_payment,
        'message': f'AI suggests "{predicted_category}" '
                  f'({confidence*100:.0f}% confidence)' if confidence > 0.5 
                  else 'Low confidence - please select manually'
    })


# =============================================================================
# VIEW & FILTER EXPENSES
# =============================================================================
@main_bp.route('/expenses')
def view_expenses():
    """View all expenses with filtering."""
    form = FilterForm()
    
    # Populate category choices for filter
    categories = Category.query.order_by(Category.name).all()
    form.category_id.choices = [('', 'All Categories')] + [(str(c.id), c.name) for c in categories]
    
    # Build query
    query = Expense.query
    
    # Apply filters
    category_id = request.args.get('category_id', '').strip()
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    search = request.args.get('search', '').strip()
    min_amount = request.args.get('min_amount', '').strip()
    max_amount = request.args.get('max_amount', '').strip()
    
    # FIX: Only filter by category if a valid integer is provided
    if category_id and category_id.isdigit():
        query = query.filter(Expense.category_id == int(category_id))
        form.category_id.data = int(category_id)
    else:
        # Is line ko 'if' ke bilkul niche barabar hona chahiye
        form.category_id.data = None
    
    if date_from:
        query = query.filter(Expense.date >= date_from)
        form.date_from.data = datetime.strptime(date_from, '%Y-%m-%d').date()
    
    if date_to:
        query = query.filter(Expense.date <= date_to)
        form.date_to.data = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    if search:
        query = query.filter(
            db.or_(
                Expense.title.ilike(f'%{search}%'),
                Expense.description.ilike(f'%{search}%'),
                Expense.tags.ilike(f'%{search}%')
            )
        )
        form.search.data = search
    
    # FIX: Safely parse min_amount
    if min_amount:
        try:
            min_val = float(min_amount)
            query = query.filter(Expense.amount >= min_val)
            form.min_amount.data = min_val
        except ValueError:
            pass
    
    # FIX: Safely parse max_amount
    if max_amount:
        try:
            max_val = float(max_amount)
            query = query.filter(Expense.amount <= max_val)
            form.max_amount.data = max_val
        except ValueError:
            pass
    
    # Order and paginate
    page = request.args.get('page', 1, type=int)
    per_page = 15
    
    pagination = query.order_by(Expense.date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    expenses = pagination.items
    
    # Calculate totals for filtered results
    filtered_total = query.with_entities(db.func.sum(Expense.amount)).scalar() or 0
    
    return render_template(
        'view_expenses.html',
        expenses=expenses,
        pagination=pagination,
        form=form,
        filtered_total=round(filtered_total, 2),
        format_currency=format_currency,
        title='View Expenses'
    )

# =============================================================================
# EDIT EXPENSE
# =============================================================================

@main_bp.route('/expenses/<int:id>/edit', methods=['GET', 'POST'])
def edit_expense(id):
    """Edit an existing expense."""
    expense = Expense.query.get_or_404(id)
    form = ExpenseForm(obj=expense)
    
    # Populate category choices
    categories = Category.query.order_by(Category.name).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        expense.title = form.title.data
        expense.amount = form.amount.data
        expense.description = form.description.data
        expense.category_id = form.category_id.data
        expense.date = form.date.data
        expense.payment_method = form.payment_method.data
        expense.is_recurring = form.is_recurring.data
        expense.tags = form.tags.data
        
        db.session.commit()
        
        flash(f'Expense "{expense.title}" updated successfully!', 'success')
        return redirect(url_for('main.view_expenses'))
    
    return render_template('edit_expense.html', form=form, expense=expense, title='Edit Expense')


# =============================================================================
# DELETE EXPENSE
# =============================================================================

@main_bp.route('/expenses/<int:id>/delete', methods=['POST'])
def delete_expense(id):
    """Delete an expense."""
    expense = Expense.query.get_or_404(id)
    
    title = expense.title
    db.session.delete(expense)
    db.session.commit()
    
    flash(f'Expense "{title}" deleted successfully!', 'success')
    return redirect(url_for('main.view_expenses'))


# =============================================================================
# AI INSIGHTS
# =============================================================================

@main_bp.route('/insights')
def insights():
    """AI-powered spending insights page."""
    from sqlalchemy import extract, func
    now = datetime.now()
    year = now.year
    month = now.month
    
    # Get all insights
    monthly_insights = insights_engine.generate_monthly_insights(year, month)
    
    # Spending prediction
    prediction = insights_engine.predict_monthly_spending(year, month)
    
    # Forecast
    forecast = insights_engine.get_spending_forecast(months_ahead=3)
    
    # Category analysis with AI analysis
    categories = Category.query.all()
    category_analysis = []
    
    for cat in categories:
        # FIX: Use extract() for SQLAlchemy 2.0 date filtering
        cat_expenses = Expense.query.filter(
            Expense.category_id == cat.id,
            extract('year', Expense.date) == year,
            extract('month', Expense.date) == month
        ).all()
        
        if cat_expenses:
            total = sum(e.amount for e in cat_expenses) if cat_expenses else 0
            count = len(cat_expenses)
            avg = total / count if count > 0 else 0
            
            # Compare with previous month
            prev_month = month - 1 if month > 1 else 12
            prev_year = year if month > 1 else year - 1
            
            prev_expenses = Expense.query.filter(
                Expense.category_id == cat.id,
                extract('year', Expense.date) == prev_year,
                extract('month', Expense.date) == prev_month
            ).all()
            prev_total = sum(e.amount for e in prev_expenses)
            
            change = total - prev_total
            change_pct = (change / prev_total * 100) if prev_total > 0 else 0
            
            category_analysis.append({
                'name': cat.name,
                'color': cat.color,
                'total': round(total, 2),
                'count': count,
                'average': round(avg, 2),
                'change': round(change, 2),
                'change_pct': round(change_pct, 1),
                'trend': 'up' if change > 0 else 'down' if change < 0 else 'same'
            })
    
    # Sort by total spent
    category_analysis.sort(key=lambda x: x['total'], reverse=True)
    
    return render_template(
        'insights.html',
        insights=monthly_insights,
        prediction=prediction,
        forecast=forecast,
        category_analysis=category_analysis,
        format_currency=format_currency,
        title='AI Insights'
    )

# =============================================================================
# CATEGORY MANAGEMENT
# =============================================================================

@main_bp.route('/categories')
def category_manager():
    """Manage expense categories."""
    categories = Category.query.order_by(Category.name).all()
    form = CategoryForm()
    return render_template(
        'category_manager.html',
        categories=categories,
        form=form,
        title='Manage Categories'
    )


@main_bp.route('/categories/add', methods=['POST'])
def add_category():
    """Add a new category."""
    form = CategoryForm()
    
    if form.validate_on_submit():
        # Check if category already exists
        existing = Category.query.filter(
            db.func.lower(Category.name) == form.name.data.lower()
        ).first()
        
        if existing:
            flash(f'Category "{form.name.data}" already exists!', 'danger')
            return redirect(url_for('main.category_manager'))
        
        category = Category(
            name=form.name.data,
            description=form.description.data,
            color=form.color.data or '#6c757d'
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash(f'Category "{category.name}" added successfully!', 'success')
    
    return redirect(url_for('main.category_manager'))


@main_bp.route('/categories/<int:id>/delete', methods=['POST'])
def delete_category(id):
    """Delete a category."""
    category = Category.query.get_or_404(id)
    
    # Check if category has expenses
    if category.expenses:
        flash(f'Cannot delete "{category.name}" - it has {len(category.expenses)} expenses. '
              'Reassign or delete those expenses first.', 'danger')
        return redirect(url_for('main.category_manager'))
    
    name = category.name
    db.session.delete(category)
    db.session.commit()
    
    flash(f'Category "{name}" deleted successfully!', 'success')
    return redirect(url_for('main.category_manager'))


# =============================================================================
# API ENDPOINTS (JSON)
# =============================================================================

@main_bp.route('/api/expenses')
def api_expenses():
    """API endpoint to get expenses as JSON."""
    expenses = Expense.query.order_by(Expense.date.desc()).all()
    return jsonify([e.to_dict() for e in expenses])


@main_bp.route('/api/summary')
def api_summary():
    """API endpoint for spending summary."""
    now = datetime.now()
    summary = get_monthly_summary(now.year, now.month)
    return jsonify(summary)


@main_bp.route('/api/categories')
def api_categories():
    """API endpoint for categories."""
    categories = Category.query.order_by(Category.name).all()
    return jsonify([c.to_dict() for c in categories])


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@main_bp.app_errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    flash('Page not found.', 'danger')
    return redirect(url_for('main.index'))


@main_bp.app_errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    db.session.rollback()
    flash('An internal error occurred. Please try again.', 'danger')
    return redirect(url_for('main.index'))