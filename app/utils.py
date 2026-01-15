import requests
import pandas as pd

# La classe OpenMeteoClient va gérer la récupération des données météo depuis l'API de Open-Meteo

class OpenMeteoClient:

    # La base de l'URL de l'API
    def __init__(self):
        self.base_url = "https://archive-api.open-meteo.com/v1/archive"

    # Récupértion des données météo
    def fetch_weather_data(self, lat, lng, d_start, d_end, params):
        url = f"{self.base_url}?latitude={lat}&longitude={lng}&start_date={d_start}&end_date={d_end}&hourly={params}"
        response = requests.get(url)
        # Il est bon d'ajouter ceci pour lever une erreur si l'API ne répond pas (ex: 404, 500)
        response.raise_for_status()
        return response.json()

# La classe WeatherDataProcessor va mettre en ordre les données récupérées

class WeatherDataProcessor:
    def __init__(self, data):
        self.data = data

    # Conversion des données JSON en DataFrame pandas
    def to_dataframe(self):
        # Vérification de sécurité si 'hourly' est absent
        if "hourly" not in self.data:
            return pd.DataFrame()
        return pd.DataFrame(self.data["hourly"])

    # Rééchantillonnage des données horaires en pas de 5 min et interpolation des valeurs manquantes
    def resample_and_interpolate(self, df):
        if df.empty: return df
        df['time'] = pd.to_datetime(df['time'])
        df = df.set_index('time')
        # On passe de l'heure (API) au pas de 5 min par interpolation
        df_5min = df.resample('5min').asfreq()
        return df_5min.interpolate(method='linear').reset_index()

    # Ajout des colonnes temporelles
    def add_time_columns(self, df):
        if df.empty: return df
        start_time = df['time'].iloc[0]
        df['secondes'] = (df['time'] - start_time).dt.total_seconds()
        df['minutes'] = df['secondes'] / 60
        df['heures'] = (df['secondes'] / 3600).astype(int)
        df['jours'] = (df['secondes'] / 86400).astype(int)
        df['pas'] = range(1, len(df) + 1)
        return df

    # Réorganisation des colonnes
    def reorganize_columns(self, df):
        if df.empty: return df
        cols = list(df.columns)
        if 'time' not in cols: return df

        # On place les colonnes temporelles juste après la colonne 'time'
        time_cols = ['pas', 'secondes', 'minutes', 'heures', 'jours']
        other_cols = [col for col in cols if col not in time_cols and col != 'time']

        new_cols = time_cols + other_cols
        return df[new_cols]
