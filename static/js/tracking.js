/**
 * Bus Live Tracking System - Real-time Map Logic
 * Handles Google Maps initialization and marker updates.
 */

let map;
let busMarker;
let infoWindow;

/**
 * Initializes the map centered on the bus's last known position
 * @param {float} lat - Latitude
 * @param {float} lng - Longitude
 * @param {string} busName - Name of the bus
 */
function initTrackingMap(lat, lng, busName) {
    const busPosition = { lat: parseFloat(lat), lng: parseFloat(lng) };

    // 1. Create the map instance
    map = new google.maps.Map(document.getElementById("map"), {
        zoom: 16,
        center: busPosition,
        mapTypeId: 'roadmap',
        streetViewControl: false,
        mapTypeControl: false
    });

    // 2. Create a custom bus marker
    busMarker = new google.maps.Marker({
        position: busPosition,
        map: map,
        title: busName,
        icon: {
            url: "https://maps.google.com/mapfiles/kml/shapes/bus.png", // Standard Google bus icon
            scaledSize: new google.maps.Size(40, 40)
        },
        animation: google.maps.Animation.DROP
    });

    // 3. Add an Info Window to show details on click
    infoWindow = new google.maps.InfoWindow({
        content: `<strong>${busName}</strong><br>Status: Live`
    });

    busMarker.addListener("click", () => {
        infoWindow.open(map, busMarker);
    });
}

/**
 * Updates the marker position smoothly without reloading the map
 * @param {int} busId - ID of the bus to track
 */
function updateMarkerPosition(busId) {
    fetch(`/get_bus_location/${busId}`)
        .then(response => response.json())
        .then(data => {
            const newPos = { lat: parseFloat(data.lat), lng: parseFloat(data.lng) };

            // Move the marker to the new coordinates
            busMarker.setPosition(newPos);

            // Smoothly pan the map to keep the bus in the center
            map.panTo(newPos);

            // Update status UI if elements exist
            const statusLabel = document.getElementById('status-text');
            if (statusLabel) {
                statusLabel.innerText = data.status;
                statusLabel.className = data.status === 'Running' ? 'text-success' : 'text-danger';
            }
        })
        .catch(error => console.error("Error fetching location:", error));
}

/**
 * Start Auto-Refresh
 * @param {int} busId 
 * @param {int} intervalSeconds 
 */
function startLiveUpdates(busId, intervalSeconds = 5) {
    setInterval(() => {
        updateMarkerPosition(busId);
    }, intervalSeconds * 1000);
}