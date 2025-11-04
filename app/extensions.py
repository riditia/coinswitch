 # Initialize db, migrate, cache, etc.
# app/extensions.py
# Initializes Flask extensions like SQLAlchemy and Migrate

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Initialize SQLAlchemy and Migrate
db = SQLAlchemy()
migrate = Migrate()
