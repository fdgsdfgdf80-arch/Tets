import os
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from models import db

def init_db(app):
    # Настройка базы данных
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///order_system.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Инициализация базы данных
    db.init_app(app)
    
    # Настройка миграций
    migrate = Migrate(app, db)
    
    return db