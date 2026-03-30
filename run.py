"""
Main Application Runner
Run: python run.py
"""
from app import create_app
import os

if __name__ == '__main__':
    app = create_app()
    
    # Run development server
    print("\n" + "="*60)
    print("🎯 INTELLIGENT SPORTS MANAGEMENT SYSTEM")
    print("="*60)
    print("\n📊 Dashboard: http://localhost:5000")
    print("🏃 Athletes: http://localhost:5000/athletes")
    print("📈 Analytics: http://localhost:5000/analytics")
    print("\n🚀 Server running in offline-first mode...")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
