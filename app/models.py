from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
from app import db  # On importe le db qui est dans __init__.py



class Climate(db.Model):
    __tablename__ = "climates"

    id = db.Column(db.Integer, primary_key=True)
    uid = db.Column(db.String(32), unique=True, nullable=False)

    # Coordonnées GPS
    longitude = db.Column(db.Numeric(9, 6), nullable=False)
    latitude = db.Column(db.Numeric(9, 6), nullable=False)

    # Dates et temps
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    creation_date = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    # Informations techniques et méta-données
    params = db.Column(db.Text, nullable=False)
    file_csv = db.Column(db.String(255), nullable=False)
    file_ecolab = db.Column(db.String(255), nullable=False)
    climate_type = db.Column(db.String(100), nullable=True)
    meta = db.Column(db.String(255), nullable=True)
    title = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Climate {self.title or self.uid}>'

