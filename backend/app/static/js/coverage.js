const map = L.map("map").setView([9.25, 12.46], 13);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19
}).addTo(map);

const stationLayer = L.layerGroup().addTo(map);
const coverageLayer = L.layerGroup().addTo(map);

const qualityColors = {
    excellent: "#087f65",
    good: "#42a66c",
    fair: "#e5b83d",
    poor: "#e47b36",
    no_coverage: "#d74747"
};

const stationSelect = document.getElementById("base-station");
const form = document.getElementById("simulation-form");
const button = document.getElementById("simulate-button");
const message = document.getElementById("message");
const summary = document.getElementById("summary");
const scenarioLabel = document.getElementById("scenario-label");

let stations = [];

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

function setMessage(text, isError = false) {
    message.textContent = text;
    message.classList.toggle("error", isError);
}

function addStationMarker(station) {
    const latitude = station.location.latitude;
    const longitude = station.location.longitude;

    const marker = L.marker([latitude, longitude]);

    marker.bindPopup(`
        <strong>${escapeHtml(station.name)}</strong><br>
        Technology: ${escapeHtml(station.technology)}<br>
        Status: ${escapeHtml(station.status)}<br>
        Frequency: ${station.frequency_mhz} MHz
    `);

    stationLayer.addLayer(marker);
}

async function loadStations() {
    try {
        const response = await fetch("/api/base-stations");

        if (!response.ok) {
            throw new Error("Could not load base stations.");
        }

        const data = await response.json();
        stations = data.base_stations || [];

        stationSelect.innerHTML = "";

        if (stations.length === 0) {
            stationSelect.innerHTML =
                '<option value="">No base stations available</option>';
            setMessage("Create a base station before running a simulation.", true);
            return;
        }

        stations.forEach(station => {
            const option = document.createElement("option");
            option.value = station.id;
            option.textContent = `${station.name} (${station.technology})`;
            stationSelect.appendChild(option);

            addStationMarker(station);
        });

        const firstStation = stations[0];
        map.setView([
            firstStation.location.latitude,
            firstStation.location.longitude
        ], 13);

        setMessage(`${stations.length} base station(s) loaded.`);
    } catch (error) {
        setMessage(error.message, true);
    }
}

function renderSummary(simulation, condition, station) {
    const counts = simulation.coverage_summary.quality_counts || {};
    const percentages =
        simulation.coverage_summary.quality_percentages || {};

    const labels = [
        ["excellent", "Excellent"],
        ["good", "Good"],
        ["fair", "Fair"],
        ["poor", "Poor"],
        ["no_coverage", "No coverage"]
    ];

    let html = `
        <div class="summary-row">
            <span>Base station</span>
            <strong>${escapeHtml(station.name)}</strong>
        </div>
        <div class="summary-row">
            <span>Condition</span>
            <strong>${condition.toUpperCase()}</strong>
        </div>
        <div class="summary-row">
            <span>Frequency</span>
            <strong>${station.frequency_mhz} MHz</strong>
        </div>
        <div class="summary-row">
            <span>Evaluated points</span>
            <strong>${simulation.evaluated_points}</strong>
        </div>
        <div class="summary-row">
            <span>Excluded points</span>
            <strong>${simulation.excluded_points}</strong>
        </div>
    `;

    labels.forEach(([key, label]) => {
        const count = counts[key] || 0;
        const percentage = percentages[key];

        html += `
            <div class="summary-row">
                <span>${label}</span>
                <strong>
                    ${count}
                    ${percentage !== undefined ? `(${percentage}%)` : ""}
                </strong>
            </div>
        `;
    });

    summary.innerHTML = html;
}

function renderCoverage(data, condition, station, radius) {
    coverageLayer.clearLayers();

    const simulation = data.simulation;
    const points = simulation.points || [];

    const center = [
        station.location.latitude,
        station.location.longitude
    ];

    const radiusCircle = L.circle(center, {
        radius: radius,
        color: "#087f65",
        weight: 1,
        fill: false,
        dashArray: "6 6"
    }).addTo(coverageLayer);

    points.forEach(point => {
        const color = qualityColors[point.coverage_quality] || "#777777";

        const marker = L.circleMarker(
            [point.latitude, point.longitude],
            {
                radius: 6,
                color: color,
                fillColor: color,
                fillOpacity: 0.85,
                weight: 1
            }
        );

        marker.bindPopup(`
            <strong>${escapeHtml(point.coverage_quality)}</strong><br>
            RSRP: ${Number(point.rsrp_dbm).toFixed(2)} dBm<br>
            Distance: ${Number(point.distance_2d_m).toFixed(1)} m
        `);

        coverageLayer.addLayer(marker);
    });

    renderSummary(simulation, condition, station);

    scenarioLabel.textContent =
        `${condition.toUpperCase()} · ${radius} m radius`;

    map.fitBounds(
        radiusCircle.getBounds(),
        { padding: [25, 25] }
    );

    setMessage(`Simulation completed. ${points.length} points displayed.`);
}

form.addEventListener("submit", async event => {
    event.preventDefault();

    const station = stations.find(
        item => item.id === stationSelect.value
    );

    if (!station) {
        setMessage("Please select a valid base station.", true);
        return;
    }

    const condition = document.getElementById("condition").value;
    const radius = Number(document.getElementById("radius").value);
    const resolution = Number(document.getElementById("resolution").value);
    const signalPower = Number(
        document.getElementById("signal-power").value
    );

    if (
        !Number.isFinite(radius) ||
        !Number.isFinite(resolution) ||
        !Number.isFinite(signalPower) ||
        radius <= 0 ||
        resolution <= 0
    ) {
        setMessage("Enter valid positive simulation parameters.", true);
        return;
    }

    button.disabled = true;
    button.textContent = "Simulating...";
    setMessage("Running coverage simulation...");

    try {
        const response = await fetch(
            `/api/base-stations/${station.id}/coverage`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    reference_signal_power_dbm: signalPower,
                    radius_m: radius,
                    resolution_m: resolution,
                    condition: condition,
                    seed: 42
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Simulation failed.");
        }

        renderCoverage(data, condition, station, radius);
    } catch (error) {
        setMessage(error.message, true);
    } finally {
        button.disabled = false;
        button.textContent = "Run simulation";
    }
});

loadStations();
