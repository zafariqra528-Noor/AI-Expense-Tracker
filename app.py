"""
AI-Powered Expense Tracker
Main application entry point.

Run with: python app.py
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src import create_app

# Create the Flask application
app = create_app(os.getenv('FLASK_ENV', 'development'))

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '1') == '1'
    
    print("=" * 60)
    print("  AI-Powered Expense Tracker")
    print("=" * 60)
    print(f"  Running at: http://127.0.0.1:{port}")
    print(f"  Debug mode: {'ON' if debug else 'OFF'}")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=port, debug=debug, use_reloader=True)