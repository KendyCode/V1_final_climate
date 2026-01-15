from flask import current_app as app, jsonify, render_template
from app import db
from app.models import Climate
import uuid
import requests
import pandas as pd
import io
import hashlib
import json
from flask import Flask, request, jsonify, send_file, send_from_directory
from app.utils import OpenMeteoClient, WeatherDataProcessor # On importe tes classes
from datetime import datetime, timezone
import os

# @app.route('/test-add')
# def test_add():
#     # On crée un objet de test
#     nouveau_climat = Climate(
#         uid=uuid.uuid4().hex,
#         longitude=2.3522,
#         latitude=48.8566,
#         start_date="2024-01-01 10:00:00",
#         end_date="2024-01-01 11:00:00",
#         params="test params",
#         file_csv="test.csv",
#         file_ecolab="test.ecolab",
#         title="Paris Test"
#     )
#
#     # On l'ajoute à la base
#     db.session.add(nouveau_climat)
#     db.session.commit()
#
#     return jsonify({"message": "Climat ajouté avec succès !", "uid": nouveau_climat.uid})

# Instances globales pour les routes
client = OpenMeteoClient()
DEFAULT_PARAMS = "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation,pressure_msl,surface_pressure,et0_fao_evapotranspiration,wind_speed_10m,wind_direction_10m,direct_radiation,direct_radiation_instant"

# --- FONCTIONS UTILITAIRES POUR LES ROUTES ---

# Récupération des arguments de la requête HTTP
def _get_request_args():
    return {
        "lat": request.args.get("lat"),
        "lng": request.args.get("lng"),
        "d_start": request.args.get("d_start"),
        "d_end": request.args.get("d_end"),
        "params": request.args.get("params", DEFAULT_PARAMS)
    }

# Récupération des données météo depuis l'API ou retourne une erreur HTTP
def _get_weather_or_404(args):
    if not all([args["lat"], args["lng"], args["d_start"], args["d_end"]]):
        return None, (jsonify({"error": "Donnée(s) manquante(s)"}), 400)
    try:
        data = client.fetch_weather_data(args["lat"], args["lng"], args["d_start"], args["d_end"], args["params"])
        if "hourly" not in data:
            return None, (jsonify({"error": "Aucune donnée météo disponible"}), 404)
        return data, None
    except Exception as e:
        return None, (jsonify({"error": str(e)}), 500)

# --- ROUTES FLASK ---

# Affiche la page d'accueil
@app.route('/')
def index():
    return render_template('index.html')

# Retour des données météo au format JSON
@app.route("/meteo")
def meteo():
    args = _get_request_args()
    data, error = _get_weather_or_404(args)
    if error: return error
    return jsonify(data)

# Téléchargement des données météo dans un fichier CSV
@app.route("/download_csv")
def download_csv():
    args = _get_request_args()
    data, error = _get_weather_or_404(args)
    if error: return error

    processor = WeatherDataProcessor(data)
    df = processor.to_dataframe()

    # Calcul des dates réelles
    date_debut = df['time'].min()
    date_fin = df['time'].max()
    requete_host = request.host_url

    # On utilise StringIO pour construire le fichier en mémoire avec le header
    output = io.StringIO()
    output.write("-BEGIN HEADER-\n")
    output.write(f"Source: api open meteo\n")
    output.write(f"Host: {requete_host}\n")
    output.write(f"User_Requested_Lat: {args['lat']}\n")
    output.write(f"User_Requested_Lon: {args['lng']}\n")
    output.write(f"API_Actual_Lat: {data.get('latitude')}\n")
    output.write(f"API_Actual_Lon: {data.get('longitude')}\n")
    output.write(f"Elevation: {data.get('elevation')}m\n")
    output.write(f"UTC_Offset_Seconds: {data.get('utc_offset_seconds')}\n")
    output.write(f"Timezone: {data.get('timezone')}\n")
    output.write(f"Timezone_Abbreviation: {data.get('timezone_abbreviation')}\n")
    output.write(f"Data_Start_Date: {date_debut}\n")
    output.write(f"Data_End_Date: {date_fin}\n")

    units_json = json.dumps(data.get('hourly_units'), ensure_ascii=False)
    output.write(f"Hourly_Units: {units_json}\n")
    output.write("-END HEADER-\n")

    # On ajoute les données Pandas à la suite
    df.to_csv(output, index=False)

    # Conversion en Bytes pour l'envoi
    final_output = io.BytesIO(output.getvalue().encode('utf-8'))
    output.close()

    return send_file(
        final_output,
        mimetype='text/csv',
        as_attachment=True,
        download_name=f"meteo_{args['lat']}_{args['lng']}.csv"
    )

# Téléchargement des données météo dans un fichier Excel
@app.route("/download_excel")
def download_excel():
    args = _get_request_args()
    data, error = _get_weather_or_404(args)
    if error: return error

    processor = WeatherDataProcessor(data)
    df = processor.to_dataframe()
    df = processor.resample_and_interpolate(df)
    df = processor.add_time_columns(df)
    df = processor.reorganize_columns(df)

    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Données')

    excel_buffer.seek(0)
    return send_file(
        excel_buffer,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f"meteo_{args['lat']}_{args['lng']}.xlsx"
    )

# Sauvegarde des données météo dans la base de données 
@app.route("/save_to_db")
def save_to_db():
    args = _get_request_args()
    data, error = _get_weather_or_404(args)
    if error: return error

    # 1. Initialisation du processeur et de l'UID
    processor = WeatherDataProcessor(data)
    df_base = processor.to_dataframe()

    # Génération de l'identifiant unique basé sur le contenu des données
    uid = hashlib.md5(json.dumps(data["hourly"], sort_keys=True).encode("utf-8")).hexdigest()

    # 2. Vérification si l'export existe déjà en BDD pour éviter les doublons
    existing = Climate.query.filter_by(uid=uid).first()
    if existing:
        return jsonify({"message": "Ces données existent déjà dans la base de données."}), 200

    # 3. Gestion du dossier de stockage physique
    export_dir = os.path.join(app.root_path, 'static', 'exports')
    if not os.path.exists(export_dir):
        os.makedirs(export_dir)

    file_csv_name = f"meteo_{uid}.csv"
    file_excel_name = f"meteo_{uid}.xlsx"
    path_csv = os.path.join(export_dir, file_csv_name)
    path_excel = os.path.join(export_dir, file_excel_name)

    # 4. Écriture du fichier CSV avec le HEADER scientifique
    date_debut = df_base['time'].min()
    date_fin = df_base['time'].max()

    with open(path_csv, 'w', encoding='utf-8') as f:
        f.write("-BEGIN HEADER-\n")
        f.write(f"Source: api open meteo\n")
        f.write(f"Host: {request.host_url}\n")

        # Traçabilité (Demandé vs Réel)
        f.write(f"User_Requested_Lat: {args['lat']}\n")
        f.write(f"User_Requested_Lon: {args['lng']}\n")
        f.write(f"API_Actual_Lat: {data.get('latitude')}\n")
        f.write(f"API_Actual_Lon: {data.get('longitude')}\n")

        # Infos géographiques et temporelles
        f.write(f"Elevation: {data.get('elevation')}m\n")
        f.write(f"UTC_Offset_Seconds: {data.get('utc_offset_seconds')}\n")
        f.write(f"Timezone: {data.get('timezone')}\n")
        f.write(f"Timezone_Abbreviation: {data.get('timezone_abbreviation')}\n")

        # Période calculée automatiquement
        f.write(f"Data_Start_Date: {date_debut}\n")
        f.write(f"Data_End_Date: {date_fin}\n")

        # Unités
        units_json = json.dumps(data.get('hourly_units'), ensure_ascii=False)
        f.write(f"Hourly_Units: {units_json}\n")

        f.write("-END HEADER-\n")

        # Insertion des données Pandas
        df_base.to_csv(f, index=False)

    # 5. Écriture du fichier Excel (format Ecolab sans header)
    df_full = processor.resample_and_interpolate(df_base)
    df_full = processor.add_time_columns(df_full)
    df_full = processor.reorganize_columns(df_full)
    df_full.to_excel(path_excel, index=False)

    # 6. Enregistrement final dans la table Climate
    nouveau_climat = Climate(
        uid=uid,
        longitude=float(args['lng']),
        latitude=float(args['lat']),
        start_date=datetime.strptime(args['d_start'], '%Y-%m-%d'),
        end_date=datetime.strptime(args['d_end'], '%Y-%m-%d'),
        params=args['params'],
        file_csv=f"static/exports/{file_csv_name}",
        file_ecolab=f"static/exports/{file_excel_name}",
        title=f"Export {args['lat']}, {args['lng']}"
    )

    db.session.add(nouveau_climat)
    db.session.commit()

    return jsonify({
        "status": "success",
        "message": "Données archivées avec succès !",
        "uid": uid,
        "csv": file_csv_name,
        "excel": file_excel_name
    })

