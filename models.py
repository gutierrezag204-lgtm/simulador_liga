from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Liga(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)
    cantidad_equipos = db.Column(db.Integer, nullable=False)


class Equipo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    liga_id = db.Column(db.Integer, db.ForeignKey("liga.id"), nullable=False)


class Partido(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    liga_id = db.Column(db.Integer, db.ForeignKey("liga.id"), nullable=False)
    jornada = db.Column(db.Integer, nullable=False)
    equipo_local_id = db.Column(db.Integer, db.ForeignKey("equipo.id"), nullable=False)
    equipo_visitante_id = db.Column(db.Integer, db.ForeignKey("equipo.id"), nullable=False)
    goles_local = db.Column(db.Integer)
    goles_visitante = db.Column(db.Integer)
    jugado = db.Column(db.Boolean, default=False)