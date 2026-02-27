from flask import Flask, render_template, request, redirect
from config import Config
from models import db, Liga, Equipo, Partido
from flask_migrate import Migrate
from collections import defaultdict

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate = Migrate(app, db)

# ==============================
# FUNCIÓN GENERAR FIXTURE
# ==============================

def generar_fixture(equipos, tipo, liga_id):
    cantidad = len(equipos)

    if cantidad % 2 != 0:
        equipos.append(None)
        cantidad += 1

    jornadas = cantidad - 1
    mitad = cantidad // 2

    lista = equipos[:]

    for jornada in range(jornadas):
        for i in range(mitad):
            local = lista[i]
            visitante = lista[cantidad - 1 - i]

            if local and visitante:
                nuevo_partido = Partido(
                    liga_id=liga_id,
                    jornada=jornada + 1,
                    equipo_local_id=local.id,
                    equipo_visitante_id=visitante.id,
                    jugado=False
                )
                db.session.add(nuevo_partido)

        lista.insert(1, lista.pop())

    db.session.commit()

    if tipo == "ida_vuelta":
        partidos_ida = Partido.query.filter_by(liga_id=liga_id).all()

        for partido in partidos_ida:
            nuevo_partido = Partido(
                liga_id=liga_id,
                jornada=partido.jornada + jornadas,
                equipo_local_id=partido.equipo_visitante_id,
                equipo_visitante_id=partido.equipo_local_id,
                jugado=False
            )
            db.session.add(nuevo_partido)

        db.session.commit()


# ==============================
# FUNCIÓN CALCULAR TABLA
# ==============================

def calcular_tabla(liga_id):
    equipos = Equipo.query.filter_by(liga_id=liga_id).all()
    partidos = Partido.query.filter_by(liga_id=liga_id).all()

    tabla = []

    for equipo in equipos:
        datos = {
            "nombre": equipo.nombre,
            "PJ": 0,
            "PG": 0,
            "PE": 0,
            "PP": 0,
            "GF": 0,
            "GC": 0,
            "DG": 0,
            "PTS": 0
        }

        for partido in partidos:
            if not partido.jugado:
                continue

            if partido.equipo_local_id == equipo.id:
                datos["PJ"] += 1
                datos["GF"] += partido.goles_local
                datos["GC"] += partido.goles_visitante

                if partido.goles_local > partido.goles_visitante:
                    datos["PG"] += 1
                    datos["PTS"] += 3
                elif partido.goles_local == partido.goles_visitante:
                    datos["PE"] += 1
                    datos["PTS"] += 1
                else:
                    datos["PP"] += 1

            elif partido.equipo_visitante_id == equipo.id:
                datos["PJ"] += 1
                datos["GF"] += partido.goles_visitante
                datos["GC"] += partido.goles_local

                if partido.goles_visitante > partido.goles_local:
                    datos["PG"] += 1
                    datos["PTS"] += 3
                elif partido.goles_visitante == partido.goles_local:
                    datos["PE"] += 1
                    datos["PTS"] += 1
                else:
                    datos["PP"] += 1

        datos["DG"] = datos["GF"] - datos["GC"]
        tabla.append(datos)

    tabla.sort(key=lambda x: (x["PTS"], x["DG"], x["GF"]), reverse=True)

    return tabla


# ==============================
# RUTAS
# ==============================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/crear_liga", methods=["GET", "POST"])
def crear_liga():
    if request.method == "POST":
        nombre = request.form["nombre"]
        tipo = request.form["tipo"]
        cantidad = int(request.form["cantidad"])

        nueva_liga = Liga(
            nombre=nombre,
            tipo=tipo,
            cantidad_equipos=cantidad
        )

        db.session.add(nueva_liga)
        db.session.commit()

        return redirect(f"/registrar_equipos/{nueva_liga.id}")

    return render_template("crear_liga.html")


@app.route("/registrar_equipos/<int:liga_id>", methods=["GET", "POST"])
def registrar_equipos(liga_id):
    liga = Liga.query.get_or_404(liga_id)

    if request.method == "POST":
        for i in range(liga.cantidad_equipos):
            nombre_equipo = request.form.get(f"equipo_{i}")
            nuevo_equipo = Equipo(
                nombre=nombre_equipo,
                liga_id=liga.id
            )
            db.session.add(nuevo_equipo)

        db.session.commit()

        equipos = Equipo.query.filter_by(liga_id=liga.id).all()
        generar_fixture(equipos, liga.tipo, liga.id)

        return redirect(f"/ver_liga/{liga.id}")

    return render_template("registrar_equipos.html", liga=liga)


# ==============================
# REGISTRAR RESULTADO
# ==============================

@app.route("/registrar_resultado/<int:partido_id>", methods=["POST"])
def registrar_resultado(partido_id):
    partido = Partido.query.get_or_404(partido_id)

    partido.goles_local = int(request.form["goles_local"])
    partido.goles_visitante = int(request.form["goles_visitante"])
    partido.jugado = True

    db.session.commit()

    return redirect(f"/ver_liga/{partido.liga_id}")


# ==============================
# VER LIGA
# ==============================

@app.route("/ver_liga/<int:liga_id>")
def ver_liga(liga_id):
    liga = Liga.query.get_or_404(liga_id)
    equipos = Equipo.query.filter_by(liga_id=liga.id).all()
    partidos = Partido.query.filter_by(liga_id=liga.id).order_by(Partido.jornada).all()

    equipos_dict = {equipo.id: equipo.nombre for equipo in equipos}

    # Agrupar por jornadas
    jornadas = defaultdict(list)
    for partido in partidos:
        jornadas[partido.jornada].append(partido)

    tabla = calcular_tabla(liga.id)

    # Verificar si todos los partidos están jugados
    total_partidos = len(partidos)
    partidos_jugados = len([p for p in partidos if p.goles_local is not None])

    liga_finalizada = partidos_jugados == total_partidos
    podio = []
    if liga_finalizada and len(tabla) >= 3:
       podio = tabla[:3]

    return render_template(
        "ver_liga.html",
        liga=liga,
        jornadas=jornadas,
        equipos_dict=equipos_dict,
        tabla=tabla,
        liga_finalizada=liga_finalizada,
        podio=podio
    )


# ==============================
# EJECUCIÓN
# ==============================

if __name__ == "__main__":
    app.run(debug=True)