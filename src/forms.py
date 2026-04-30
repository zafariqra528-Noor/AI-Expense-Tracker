"""
WTForms definitions for the Expense Tracker application.
"""

from flask_wtf import FlaskForm
from wtforms import (
    StringField, FloatField, TextAreaField, SelectField,
    DateField, BooleanField, SubmitField, HiddenField
)
from wtforms.validators import (
    DataRequired, Length, NumberRange, Optional, ValidationError
)
from datetime import date


class ExpenseForm(FlaskForm):
    """Form for adding/editing expenses."""
    
    title = StringField(
        'Expense Title',
        validators=[
            DataRequired(message='Please enter an expense title.'),
            Length(min=2, max=200, message='Title must be between 2 and 200 characters.')
        ],
        render_kw={
            'placeholder': 'e.g., Grocery shopping at Walmart',
            'class': 'form-control',
            'autocomplete': 'off'
        }
    )
    
    amount = FloatField(
        'Amount ($)',
        validators=[
            DataRequired(message='Please enter an amount.'),
            NumberRange(min=0.01, message='Amount must be greater than 0.')
        ],
        render_kw={
            'placeholder': '0.00',
            'class': 'form-control',
            'step': '0.01',
            'min': '0.01'
        }
    )
    
    description = TextAreaField(
        'Description (Optional)',
        validators=[Optional(), Length(max=1000)],
        render_kw={
            'placeholder': 'Add details about this expense...',
            'class': 'form-control',
            'rows': 3
        }
    )
    
    category_id = SelectField(
        'Category',
        coerce=int,
        validators=[DataRequired(message='Please select a category.')],
        render_kw={'class': 'form-select'}
    )
    
    date = DateField(
        'Date',
        validators=[DataRequired(message='Please select a date.')],
        default=date.today,
        render_kw={'class': 'form-control', 'type': 'date'}
    )
    
    payment_method = SelectField(
        'Payment Method',
        choices=[
            ('Cash', 'Cash'),
            ('Card', 'Credit/Debit Card'),
            ('Digital Wallet', 'Digital Wallet (PayPal, Venmo, etc.)'),
            ('Bank Transfer', 'Bank Transfer')
        ],
        default='Cash',
        render_kw={'class': 'form-select'}
    )
    
    is_recurring = BooleanField(
        'This is a recurring expense',
        render_kw={'class': 'form-check-input'}
    )
    
    tags = StringField(
        'Tags (comma-separated)',
        validators=[Optional(), Length(max=500)],
        render_kw={
            'placeholder': 'e.g., urgent, business, personal',
            'class': 'form-control'
        }
    )
    
    ai_suggested_category = HiddenField('AI Suggested Category')
    ai_confidence_score = HiddenField('AI Confidence Score')
    
    submit = SubmitField(
        'Save Expense',
        render_kw={'class': 'btn btn-primary'}
    )
    
    def validate_date(self, field):
        """Ensure date is not in the future."""
        if field.data > date.today():
            raise ValidationError('Date cannot be in the future.')


class CategoryForm(FlaskForm):
    """Form for adding/editing categories."""
    
    name = StringField(
        'Category Name',
        validators=[
            DataRequired(message='Please enter a category name.'),
            Length(min=2, max=100, message='Name must be between 2 and 100 characters.')
        ],
        render_kw={
            'placeholder': 'e.g., Electronics',
            'class': 'form-control'
        }
    )
    
    description = TextAreaField(
        'Description (Optional)',
        validators=[Optional(), Length(max=500)],
        render_kw={
            'placeholder': 'Brief description of this category...',
            'class': 'form-control',
            'rows': 2
        }
    )
    
    color = StringField(
        'Color',
        validators=[Optional()],
        default='#6c757d',
        render_kw={
            'type': 'color',
            'class': 'form-control form-control-color'
        }
    )
    
    submit = SubmitField(
        'Save Category',
        render_kw={'class': 'btn btn-primary'}
    )


class FilterForm(FlaskForm):
    """Form for filtering expenses."""
    
    category_id = SelectField(
        'Category',
        coerce=int,
        validators=[Optional()],
        render_kw={'class': 'form-select'}
    )
    
    date_from = DateField(
        'From Date',
        validators=[Optional()],
        render_kw={'class': 'form-control', 'type': 'date'}
    )
    
    date_to = DateField(
        'To Date',
        validators=[Optional()],
        render_kw={'class': 'form-control', 'type': 'date'}
    )
    
    search = StringField(
        'Search',
        validators=[Optional()],
        render_kw={
            'placeholder': 'Search expenses...',
            'class': 'form-control'
        }
    )
    
    min_amount = FloatField(
        'Min Amount',
        validators=[Optional(), NumberRange(min=0)],
        render_kw={
            'placeholder': '0.00',
            'class': 'form-control',
            'step': '0.01'
        }
    )
    
    max_amount = FloatField(
        'Max Amount',
        validators=[Optional(), NumberRange(min=0)],
        render_kw={
            'placeholder': '999999.99',
            'class': 'form-control',
            'step': '0.01'
        }
    )
    
    submit = SubmitField(
        'Apply Filters',
        render_kw={'class': 'btn btn-primary'}
    )
    
    def validate_date_to(self, field):
        """Ensure date_to is not before date_from."""
        if self.date_from.data and field.data:
            if field.data < self.date_from.data:
                raise ValidationError('End date must be after start date.')