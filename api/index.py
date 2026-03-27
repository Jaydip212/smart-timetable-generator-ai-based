"""
Vercel Entry Point for Smart Timetable Generator
This file is the serverless function handler for Vercel deployment.
"""
import sys
import os

# Add backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app import create_app, seed_demo_data
from models import db

# Create Flask app
app = create_app()

# Initialize DB and seed data on cold start
with app.app_context():
    db.create_all()
    seed_demo_data()

# Vercel needs the app to be named 'app' (WSGI handler)
