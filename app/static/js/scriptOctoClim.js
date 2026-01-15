class WeatherMap {
    constructor() {
        this.map = L.map('map').setView([48.8566, 2.3522], 12);
        this.marker = L.marker([48.8566, 2.3522]).addTo(this.map).bindPopup('Paris, France').openPopup();
        this.setupMap();
        this.setupEventListeners();
    }

    // Initialisation de la carte
    setupMap() {
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; OpenStreetMap contributors'
        }).addTo(this.map);
    }

    // Configuration des écouteurs d'événements
    setupEventListeners() {
        this.map.on('click', (e) => this.handleMapClick(e));
        document.getElementById('goBtn').addEventListener('click', () => this.handleGoButton());
        document.getElementById('saveToDb').addEventListener('click', () => this.handleSaveToDb());
    }

    // Nouvelle méthode
    handleSaveToDb() {
        const lat = document.getElementById('latInput').value;
        const lng = document.getElementById('lngInput').value;
        const d_start = document.getElementById('startDate').value;
        const d_end = document.getElementById('endDate').value;
        const params = this.getSelectedParams();

        fetch(`/save_to_db?lat=${lat}&lng=${lng}&d_start=${d_start}&d_end=${d_end}&params=${params}`)
            .then(res => res.json())
            .then(data => {
                alert(data.message || data.error);
            })
            .catch(err => console.error("Erreur sauvegarde :", err));
    }

    // Gestion du clic sur la carte
    handleMapClick(e) {
        const lat = e.latlng.lat;
        const lng = e.latlng.lng;
        const d_start = document.getElementById('startDate').value;
        const d_end = document.getElementById('endDate').value;

        if (!d_start || !d_end) {
            alert("Veuillez sélectionner une date de début et une date de fin.");
            return;
        }

        this.updateMarker(lat, lng);
        this.updateInputs(lat, lng, d_start, d_end);
        this.updateCoordsText(lat, lng);
        this.fetchWeatherData(lat, lng, d_start, d_end);
        this.updateAccessLinks(lat, lng, d_start, d_end);
    }

    // Gestion du bouton "Go"
    handleGoButton() {
        const lat = parseFloat(document.getElementById('latInput').value);
        const lng = parseFloat(document.getElementById('lngInput').value);
        const d_start = document.getElementById('startDate').value;
        const d_end = document.getElementById('endDate').value;

        if (isNaN(lat) || isNaN(lng) || !d_start || !d_end) {
            alert("Veuillez saisir une latitude, une longitude et des dates valides.");
            return;
        }

        this.map.setView([lat, lng], 12);
        this.updateMarker(lat, lng);
        this.updateCoordsText(lat, lng);
        this.updateAccessLinks(lat, lng, d_start, d_end);
    }

    // Mise à jour du marqueur
    updateMarker(lat, lng) {
        this.marker.setLatLng([lat, lng]).bindPopup(`Coordonnées : ${lat}, ${lng}`).openPopup();
    }

    // Mise à jour des champs de saisie
    updateInputs(lat, lng, d_start, d_end) {
        if (document.getElementById('latInput')) document.getElementById('latInput').value = lat;
        if (document.getElementById('lngInput')) document.getElementById('lngInput').value = lng;
        if (document.getElementById('startDate')) document.getElementById('startDate').value = d_start;
        if (document.getElementById('endDate')) document.getElementById('endDate').value = d_end;
    }

    // Mise à jour du texte des coordonnées
    updateCoordsText(lat, lng) {
        if (document.getElementById('coords')) {
            document.getElementById('coords').textContent = `Coordonnées : ${lat}, ${lng}`;
        }
    }

    // Appel fetch pour récupérer les données météo
    fetchWeatherData(lat, lng, d_start, d_end) {
        fetch(`/meteo?lat=${lat}&lng=${lng}&d_start=${d_start}&d_end=${d_end}`)
            .then(res => res.json())
            .then(data => console.log("Données météo reçues :", data))
            .catch(error => console.error("Erreur Fetch :", error));
    }

    // Mise à jour des liens d'accès aux données
    updateAccessLinks(lat, lng, d_start, d_end) {
        const params = this.getSelectedParams();
        const link = document.getElementById('accessLink');
        const csvLink = document.getElementById('downloadCSV');
        const excelLink = document.getElementById('downloadExcel');
        const dbBtn = document.getElementById('saveToDb');
        if (dbBtn) dbBtn.style.display = 'inline-block';

        if (csvLink && excelLink) {
            link.href = `/meteo?lat=${lat}&lng=${lng}&d_start=${d_start}&d_end=${d_end}&params=${params}`;
            csvLink.href = `/download_csv?lat=${lat}&lng=${lng}&d_start=${d_start}&d_end=${d_end}&params=${params}`;
            excelLink.href = `/download_excel?lat=${lat}&lng=${lng}&d_start=${d_start}&d_end=${d_end}&params=${params}`;

            link.style.display = 'inline-block';
            csvLink.style.display = 'inline-block';
            excelLink.style.display = 'inline-block';

            link.textContent = `Accéder aux données (${lat.toFixed(2)}, ${lng.toFixed(2)})`;
        }
    }

    // Récupération des paramètres sélectionnés
    getSelectedParams() {
        const checkboxes = document.querySelectorAll('input[name="param"]:checked');
        return Array.from(checkboxes).map(cb => cb.value).join(',');
    }
}

// Initialisation
document.addEventListener('DOMContentLoaded', () => {
    new WeatherMap();
});
