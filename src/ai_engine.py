"""
AI Engine for Expense Tracker.
Provides intelligent expense categorization and spending insights
using rule-based ML approaches (no external API dependencies).
"""

import re
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, date
from typing import List, Dict, Tuple, Optional

from src.extensions import db
from src.models import Expense, Category, SpendingPattern


class AICategorizationEngine:
    """
    Rule-based AI engine for automatic expense categorization.
    Uses keyword matching, historical patterns, and confidence scoring.
    """
    
    # Keyword mappings for each category
    CATEGORY_KEYWORDS = {
        'Food & Dining': [
            'restaurant', 'cafe', 'coffee', 'lunch', 'dinner', 'breakfast',
            'brunch', 'pizza', 'burger', 'sushi', 'taco', 'food', 'meal',
            'delivery', 'grubhub', 'doordash', 'uber eats', 'seamless',
            'mcdonalds', 'starbucks', 'chipotle', 'subway', 'dominos',
            'kfc', 'wendys', 'taco bell', 'dining', 'eat', 'bistro',
            'bakery', 'donut', 'ice cream', 'fast food', 'takeout'
        ],
        'Transportation': [
            'uber', 'lyft', 'taxi', 'cab', 'gas', 'fuel', 'petrol',
            'bus', 'train', 'subway', 'metro', 'transit', 'parking',
            'toll', 'car', 'auto', 'vehicle', 'maintenance', 'repair',
            'oil change', 'tire', 'inspection', 'registration', 'license',
            'ride', 'commute', 'transport', 'fare', 'ticket', 'transit'
        ],
        'Shopping': [
            'amazon', 'walmart', 'target', 'costco', 'best buy', 'mall',
            'store', 'shop', 'purchase', 'buy', 'clothing', 'shoes',
            'electronics', 'gadget', 'accessory', 'fashion', 'apparel',
            'retail', 'online', 'order', 'delivery', 'package', 'item',
            'sale', 'discount', 'deal', 'coupon', 'wish', 'ebay', 'etsy'
        ],
        'Entertainment': [
            'netflix', 'spotify', 'hulu', 'disney', 'hbo', 'prime video',
            'movie', 'cinema', 'theater', 'concert', 'show', 'game',
            'gaming', 'playstation', 'xbox', 'nintendo', 'steam',
            'ticket', 'event', 'festival', 'party', 'club', 'bar',
            'nightlife', 'streaming', 'subscription', 'hobby', 'fun',
            'amusement', 'park', 'arcade', 'bowling', 'golf', 'sports'
        ],
        'Bills & Utilities': [
            'electric', 'gas', 'water', 'sewer', 'trash', 'utility',
            'bill', 'phone', 'mobile', 'internet', 'wifi', 'cable',
            'subscription', 'service', 'fee', 'charge', 'payment',
            'due', 'monthly', 'recurring', 'statement', 'invoice',
            'power', 'energy', 'utility bill', 'cell phone', 'broadband'
        ],
        'Healthcare': [
            'doctor', 'hospital', 'clinic', 'medical', 'health', 'dental',
            'pharmacy', 'prescription', 'medicine', 'drug', 'vitamin',
            'insurance', 'copay', 'deductible', 'therapy', 'counseling',
            'urgent care', 'emergency', 'surgery', 'checkup', 'exam',
            'lab', 'test', 'xray', 'scan', 'appointment', 'specialist'
        ],
        'Education': [
            'tuition', 'school', 'college', 'university', 'course',
            'class', 'book', 'textbook', 'supply', 'material', 'fee',
            'student', 'loan', 'scholarship', 'education', 'learning',
            'training', 'certification', 'exam', 'test prep', 'tutor',
            'workshop', 'seminar', 'conference', 'online course', 'udemy',
            'coursera', 'skillshare', 'linkedin learning', 'pluralsight'
        ],
        'Travel': [
            'hotel', 'motel', 'airbnb', 'flight', 'airline', 'ticket',
            'vacation', 'trip', 'travel', 'tour', 'booking', 'reservation',
            'luggage', 'passport', 'visa', 'rental car', 'taxi abroad',
            'souvenir', 'excursion', 'cruise', 'resort', 'hostel',
            'airport', ' baggage', 'mileage', 'travel insurance'
        ],
        'Groceries': [
            'grocery', 'supermarket', 'market', 'food store', 'produce',
            'vegetable', 'fruit', 'meat', 'dairy', 'bread', 'cereal',
            'snack', 'beverage', 'drink', 'organic', 'fresh', 'frozen',
            'pantry', 'ingredient', 'cooking', 'recipe', 'kroger',
            'safeway', 'whole foods', 'trader joes', 'aldi', 'lidl',
            'wegmans', 'publix', 'heb', 'costco grocery', 'sam club'
        ],
        'Rent & Housing': [
            'rent', 'mortgage', 'housing', 'apartment', 'lease',
            'property', 'maintenance', 'repair', 'furniture', 'decor',
            'appliance', 'home', 'house', 'condo', 'hoa', 'dues',
            'renovation', 'remodel', 'cleaning', 'landscaping', 'garden',
            'supply', 'hardware', 'home depot', 'lowes', 'ikea'
        ],
        'Insurance': [
            'insurance', 'premium', 'policy', 'coverage', 'claim',
            'auto insurance', 'health insurance', 'life insurance',
            'home insurance', 'renters insurance', 'dental insurance',
            'vision insurance', 'disability', 'liability', 'broker'
        ],
        'Savings & Investments': [
            'savings', 'investment', 'stock', 'bond', 'mutual fund',
            'etf', 'retirement', '401k', 'ira', 'roth', 'pension',
            'dividend', 'interest', 'portfolio', 'brokerage', 'trade',
            'crypto', 'bitcoin', 'ethereum', 'wallet', 'exchange',
            'deposit', 'transfer', 'acorns', 'robinhood', 'fidelity',
            'vanguard', 'charles schwab', 'etrade', 'td ameritrade'
        ],
        'Personal Care': [
            'haircut', 'salon', 'spa', 'massage', 'nail', 'beauty',
            'cosmetic', 'skincare', 'makeup', 'perfume', 'fragrance',
            'toiletries', 'hygiene', 'grooming', 'barber', 'stylist',
            'facial', 'waxing', 'tanning', 'gym', 'fitness', 'yoga',
            'pilates', 'workout', 'membership', 'trainer', 'supplement'
        ],
        'Gifts & Donations': [
            'gift', 'present', 'donation', 'charity', 'nonprofit',
            'fundraising', 'contribution', 'tithe', 'offering',
            'birthday', 'holiday', 'wedding', 'anniversary', 'baby shower',
            'graduation', 'christmas', 'thanksgiving', 'valentine',
            'go fund me', 'kickstarter', 'patreon', 'subscription gift'
        ],
        'Miscellaneous': [
            'misc', 'other', 'various', 'general', 'uncategorized',
            'unknown', 'random', 'assorted', 'mixed', 'diverse',
            'fee', 'charge', 'penalty', 'fine', 'tax', 'refund',
            'adjustment', 'correction', 'balance', 'transfer', 'atm'
        ]
    }
    
    # Payment method hints
    PAYMENT_HINTS = {
        'Card': ['card', 'credit', 'debit', 'visa', 'mastercard', 'amex', 'discover'],
        'Digital Wallet': ['paypal', 'venmo', 'zelle', 'apple pay', 'google pay', 'cash app'],
        'Bank Transfer': ['transfer', 'wire', 'ach', 'direct deposit', 'bank', 'checking', 'savings']
    }
    
    def __init__(self):
        self._build_keyword_index()
        self._load_historical_patterns()
    
    def _build_keyword_index(self):
        """Build an inverted index for fast keyword lookup."""
        self.keyword_index = {}
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                self.keyword_index[keyword.lower()] = category
    
    def _load_historical_patterns(self):
        """Load historical expense patterns from database."""
        self.historical_patterns = {}
        try:
            # Get all expenses grouped by title keywords
            expenses = Expense.query.all()
            for expense in expenses:
                if expense.category:
                    words = self._tokenize(expense.title + ' ' + (expense.description or ''))
                    for word in words:
                        if word not in self.historical_patterns:
                            self.historical_patterns[word] = Counter()
                        self.historical_patterns[word][expense.category.name] += 1
        except Exception:
            self.historical_patterns = {}
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into meaningful words."""
        # Clean and normalize
        text = text.lower()
        # Remove special characters but keep spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        # Split into words
        words = text.split()
        # Filter out very short words and common stop words
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
                      'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
                      'would', 'could', 'should', 'may', 'might', 'must', 'shall',
                      'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in',
                      'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into',
                      'through', 'during', 'before', 'after', 'above', 'below',
                      'between', 'under', 'again', 'further', 'then', 'once',
                      'here', 'there', 'when', 'where', 'why', 'how', 'all',
                      'each', 'few', 'more', 'most', 'other', 'some', 'such',
                      'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than',
                      'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because',
                      'until', 'while', 'this', 'that', 'these', 'those', 'i',
                      'me', 'my', 'myself', 'we', 'our', 'you', 'your', 'he',
                      'him', 'his', 'she', 'her', 'it', 'its', 'they', 'them',
                      'their', 'what', 'which', 'who', 'whom', 'am', 'pm',
                      'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug',
                      'sep', 'oct', 'nov', 'dec', 'january', 'february', 'march',
                      'april', 'june', 'july', 'august', 'september', 'october',
                      'november', 'december', 'mon', 'tue', 'wed', 'thu', 'fri',
                      'sat', 'sun', 'monday', 'tuesday', 'wednesday', 'thursday',
                      'friday', 'saturday', 'sunday', 'st', 'nd', 'rd', 'th',
                      'one', 'two', 'three', 'four', 'five', 'six', 'seven',
                      'eight', 'nine', 'ten', 'first', 'second', 'third', 'last',
                      'next', 'previous', 'today', 'tomorrow', 'yesterday'}
        
        filtered = []
        for word in words:
            if len(word) >= 2 and word not in stop_words and not word.isdigit():
                filtered.append(word)
            elif word.isdigit() and len(word) >= 3:  # Keep longer numbers (might be amounts)
                filtered.append(word)
        
        return filtered
    
    def _calculate_confidence(self, scores: Dict[str, float]) -> float:
        """Calculate confidence score from category scores."""
        if not scores:
            return 0.0
        
        sorted_scores = sorted(scores.values(), reverse=True)
        if len(sorted_scores) == 1:
            return min(sorted_scores[0], 1.0)
        
        # Confidence is higher when top score is much higher than second
        top_score = sorted_scores[0]
        second_score = sorted_scores[1] if len(sorted_scores) > 1 else 0
        
        if top_score == 0:
            return 0.0
        
        ratio = (top_score - second_score) / top_score
        confidence = top_score * (0.5 + 0.5 * ratio)
        
        return min(confidence, 1.0)
    
    def predict_category(self, title: str, description: str = '', amount: float = 0.0) -> Tuple[str, float]:
        """
        Predict the category for an expense based on its details.
        
        Args:
            title: Expense title
            description: Expense description
            amount: Expense amount
        
        Returns:
            Tuple of (predicted_category_name, confidence_score)
        """
        combined_text = f"{title} {description or ''}"
        tokens = self._tokenize(combined_text)
        
        category_scores = defaultdict(float)
        
        # 1. Keyword matching (weight: 0.5)
        for token in tokens:
            if token in self.keyword_index:
                matched_category = self.keyword_index[token]
                category_scores[matched_category] += 0.5
        
        # 2. Historical pattern matching (weight: 0.3)
        for token in tokens:
            if token in self.historical_patterns:
                total = sum(self.historical_patterns[token].values())
                for cat, count in self.historical_patterns[token].items():
                    category_scores[cat] += 0.3 * (count / total)
        
        # 3. Amount-based heuristics (weight: 0.2)
        amount_category = self._amount_heuristic(amount)
        if amount_category:
            category_scores[amount_category] += 0.2
        
        # 4. Payment method hints from description
        for method, hints in self.PAYMENT_HINTS.items():
            for hint in hints:
                if hint in combined_text.lower():
                    # Slight boost for certain payment methods
                    if method == 'Digital Wallet' and amount < 50:
                        category_scores['Food & Dining'] += 0.1
        
        if not category_scores:
            return 'Miscellaneous', 0.0
        
        # Get the highest scoring category
        best_category = max(category_scores, key=category_scores.get)
        confidence = self._calculate_confidence(dict(category_scores))
        
        return best_category, round(confidence, 3)
    
    def _amount_heuristic(self, amount: float) -> Optional[str]:
        """Use amount to suggest category."""
        if amount > 500:
            return 'Rent & Housing'  # Large amounts often housing-related
        elif amount > 200:
            return 'Shopping'  # Medium-large amounts often shopping
        elif amount < 10:
            return 'Food & Dining'  # Small amounts often food
        return None
    
    def suggest_tags(self, title: str, description: str = '') -> List[str]:
        """Suggest tags based on expense content."""
        combined = f"{title} {description or ''}".lower()
        suggestions = []
        
        tag_mappings = {
            'urgent': ['urgent', 'emergency', 'asap', 'important'],
            'recurring': ['monthly', 'weekly', 'subscription', 'bill', 'recurring'],
            'business': ['business', 'work', 'office', 'client', 'meeting'],
            'personal': ['personal', 'family', 'home', 'private'],
            'shared': ['split', 'shared', 'roommate', 'group', 'friend'],
            'luxury': ['luxury', 'premium', 'high-end', 'designer', 'expensive'],
            'budget': ['budget', 'cheap', 'sale', 'discount', 'deal', 'save']
        }
        
        for tag, keywords in tag_mappings.items():
            if any(kw in combined for kw in keywords):
                suggestions.append(tag)
        
        return suggestions[:3]  # Max 3 tags
    
    def detect_payment_method(self, description: str = '') -> str:
        """Detect payment method from description."""
        desc_lower = description.lower() if description else ''
        
        for method, hints in self.PAYMENT_HINTS.items():
            if any(hint in desc_lower for hint in hints):
                return method
        
        return 'Cash'


class SpendingInsightsEngine:
    """
    Generate intelligent spending insights and patterns.
    """
    
    def __init__(self):
        self.ai_categorizer = AICategorizationEngine()
    
    def generate_monthly_insights(self, year: int = None, month: int = None) -> List[Dict]:
        """
        Generate insights for a specific month.
        
        Returns:
            List of insight dictionaries
        """
        if year is None or month is None:
            now = datetime.now()
            year = now.year
            month = now.month
        
        insights = []
        
        # Get all expenses for the month
        from calendar import monthrange
        start_date = date(year, month, 1)
        end_date = date(year, month, monthrange(year, month)[1])
        
        expenses = Expense.query.filter(
            Expense.date >= start_date,
            Expense.date <= end_date
        ).all()
        
        if not expenses:
            return [{
                'type': 'info',
                'title': 'No Data Available',
                'description': 'No expenses recorded for this month yet.',
                'severity': 'info',
                'icon': 'info-circle'
            }]
        
        total_spent = sum(e.amount for e in expenses)
        expense_count = len(expenses)
        
        # 1. Top spending category
        category_totals = defaultdict(float)
        for e in expenses:
            if e.category:
                category_totals[e.category.name] += e.amount
        
        if category_totals:
            top_category = max(category_totals, key=category_totals.get)
            top_amount = category_totals[top_category]
            top_percentage = (top_amount / total_spent * 100) if total_spent > 0 else 0
            
            insights.append({
                'type': 'category_leader',
                'title': f'Top Spending: {top_category}',
                'description': f'You spent ${top_amount:.2f} on {top_category}, '
                              f'which is {top_percentage:.1f}% of your total spending.',
                'severity': 'warning' if top_percentage > 40 else 'info',
                'icon': 'chart-pie',
                'value': top_amount,
                'percentage': top_percentage
            })
        
        # 2. Daily average
        days_in_month = monthrange(year, month)[1]
        daily_avg = total_spent / days_in_month
        
        insights.append({
            'type': 'daily_average',
            'title': 'Daily Spending Average',
            'description': f'Your daily average is ${daily_avg:.2f} '
                          f'(${total_spent:.2f} over {days_in_month} days).',
            'severity': 'info',
            'icon': 'calendar-day',
            'value': daily_avg
        })
        
        # 3. Compare with previous month
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        prev_start = date(prev_year, prev_month, 1)
        prev_end = date(prev_year, prev_month, monthrange(prev_year, prev_month)[1])
        
        prev_expenses = Expense.query.filter(
            Expense.date >= prev_start,
            Expense.date <= prev_end
        ).all()
        
        if prev_expenses:
            prev_total = sum(e.amount for e in prev_expenses)
            change = total_spent - prev_total
            change_pct = (change / prev_total * 100) if prev_total > 0 else 0
            
            severity = 'success' if change < 0 else 'warning' if change > prev_total * 0.2 else 'info'
            
            insights.append({
                'type': 'monthly_comparison',
                'title': 'Month-over-Month Change',
                'description': f'You spent ${abs(change):.2f} '
                              f'{"less" if change < 0 else "more"} than last month '
                              f'({abs(change_pct):.1f}% {"decrease" if change < 0 else "increase"}).',
                'severity': severity,
                'icon': 'arrow-trend-down' if change < 0 else 'arrow-trend-up',
                'value': change,
                'percentage': change_pct
            })
        
        # 4. Spending trend (week by week)
        weekly_spending = defaultdict(float)
        for e in expenses:
            week_num = e.date.isocalendar()[1]
            weekly_spending[week_num] += e.amount
        
        if len(weekly_spending) > 1:
            weeks = sorted(weekly_spending.keys())
            first_week = weekly_spending[weeks[0]]
            last_week = weekly_spending[weeks[-1]]
            
            if first_week > 0:
                trend = ((last_week - first_week) / first_week) * 100
                if abs(trend) > 30:
                    insights.append({
                        'type': 'weekly_trend',
                        'title': 'Weekly Spending Trend',
                        'description': f'Your spending {"increased" if trend > 0 else "decreased"} '
                                      f'by {abs(trend):.1f}% from the first to last week.',
                        'severity': 'warning' if trend > 0 else 'success',
                        'icon': 'chart-line',
                        'value': trend
                    })
        
        # 5. Unusual expenses (outliers)
        if expense_count >= 5:
            amounts = [e.amount for e in expenses]
            mean = sum(amounts) / len(amounts)
            variance = sum((x - mean) ** 2 for x in amounts) / len(amounts)
            std_dev = math.sqrt(variance) if variance > 0 else 0
            
            for e in expenses:
                if std_dev > 0 and e.amount > mean + 2 * std_dev:
                    insights.append({
                        'type': 'unusual_expense',
                        'title': 'Unusual Expense Detected',
                        'description': f'${e.amount:.2f} for "{e.title}" is significantly '
                                      f'higher than your average (${mean:.2f}).',
                        'severity': 'warning',
                        'icon': 'exclamation-triangle',
                        'value': e.amount
                    })
                    break  # Only show one outlier
        
        # 6. Category diversification
        if len(category_totals) == 1:
            insights.append({
                'type': 'diversification',
                'title': 'Limited Category Diversity',
                'description': 'All your spending is in one category. '
                              'Consider tracking expenses across more categories.',
                'severity': 'info',
                'icon': 'layer-group'
            })
        
        # 7. Recurring expense detection
        title_counts = Counter(e.title for e in expenses)
        recurring = {title: count for title, count in title_counts.items() if count >= 2}
        
        if recurring:
            most_common = max(recurring, key=recurring.get)
            insights.append({
                'type': 'recurring_pattern',
                'title': 'Recurring Expense Pattern',
                'description': f'"{most_common}" appears {recurring[most_common]} times this month. '
                              'Consider marking it as recurring.',
                'severity': 'info',
                'icon': 'repeat',
                'value': recurring[most_common]
            })
        
        return insights
    
    def predict_monthly_spending(self, year: int = None, month: int = None) -> Dict:
        """
        Predict spending for the current month based on historical data.
        """
        if year is None or month is None:
            now = datetime.now()
            year = now.year
            month = now.month
        
        # Get last 3 months of data
        historical = []
        for i in range(1, 4):
            m = month - i
            y = year
            if m <= 0:
                m += 12
                y -= 1
            
            start = date(y, m, 1)
            from calendar import monthrange
            end = date(y, m, monthrange(y, m)[1])
            
            month_expenses = Expense.query.filter(
                Expense.date >= start,
                Expense.date <= end
            ).all()
            
            historical.append({
                'year': y,
                'month': m,
                'total': sum(e.amount for e in month_expenses),
                'count': len(month_expenses)
            })
        
        if not any(h['total'] > 0 for h in historical):
            return {
                'predicted_total': 0,
                'confidence': 0,
                'method': 'insufficient_data',
                'message': 'Not enough historical data for prediction.'
            }
        
        # Simple moving average prediction
        valid_months = [h['total'] for h in historical if h['total'] > 0]
        predicted = sum(valid_months) / len(valid_months)
        
        # Add slight upward trend adjustment
        if len(valid_months) >= 2:
            trend = (valid_months[0] - valid_months[-1]) / len(valid_months)
            predicted += trend * 0.3  # Conservative trend
        
        # Calculate confidence based on data consistency
        if len(valid_months) >= 2:
            mean = sum(valid_months) / len(valid_months)
            variance = sum((x - mean) ** 2 for x in valid_months) / len(valid_months)
            std_dev = math.sqrt(variance) if variance > 0 else 0
            cv = (std_dev / mean) if mean > 0 else 0
            confidence = max(0, min(1, 1 - cv))
        else:
            confidence = 0.5
        
        return {
            'predicted_total': round(predicted, 2),
            'confidence': round(confidence, 3),
            'method': 'moving_average',
            'historical_average': round(mean, 2) if len(valid_months) >= 2 else round(valid_months[0], 2),
            'message': f'Based on your last {len(valid_months)} months, '
                      f'you might spend around ${predicted:.2f} this month.'
        }
    
    def get_spending_forecast(self, months_ahead: int = 3) -> List[Dict]:
        """
        Generate spending forecast for upcoming months.
        """
        now = datetime.now()
        forecasts = []
        
        # Get historical monthly totals
        historical_months = []
        for i in range(6, 0, -1):
            m = now.month - i
            y = now.year
            if m <= 0:
                m += 12
                y -= 1
            
            start = date(y, m, 1)
            from calendar import monthrange
            end = date(y, m, monthrange(y, m)[1])
            
            expenses = Expense.query.filter(
                Expense.date >= start,
                Expense.date <= end
            ).all()
            
            historical_months.append(sum(e.amount for e in expenses))
        
        if not historical_months or sum(historical_months) == 0:
            return []
        
        # Calculate trend
        n = len(historical_months)
        if n >= 2:
            x_mean = sum(range(n)) / n
            y_mean = sum(historical_months) / n
            
            numerator = sum((i - x_mean) * (historical_months[i] - y_mean) for i in range(n))
            denominator = sum((i - x_mean) ** 2 for i in range(n))
            
            slope = numerator / denominator if denominator != 0 else 0
            intercept = y_mean - slope * x_mean
        else:
            slope = 0
            intercept = historical_months[0] if historical_months else 0
        
        # Generate forecasts
        for i in range(1, months_ahead + 1):
            forecast_month = now.month + i
            forecast_year = now.year
            while forecast_month > 12:
                forecast_month -= 12
                forecast_year += 1
            
            predicted = intercept + slope * (n + i - 1)
            predicted = max(0, predicted)  # Can't be negative
            
            forecasts.append({
                'year': forecast_year,
                'month': forecast_month,
                'month_name': datetime(forecast_year, forecast_month, 1).strftime('%B'),
                'predicted_amount': round(predicted, 2),
                'trend': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable'
            })
        
        return forecasts


# Global instances
ai_categorizer = AICategorizationEngine()
insights_engine = SpendingInsightsEngine()