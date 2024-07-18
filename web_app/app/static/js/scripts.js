function runAllureServer() {
    // AJAX-Anfrage senden, um den Allure-Bericht zu generieren und den Webserver zu starten
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/run_allure_server", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4 && xhr.status === 200) {
            // Erfolgreiche Antwort erhalten
            showNotification("Test reports are executed in a new window.");
        }
    };
    xhr.send(JSON.stringify({}));
}

function enableAllureButton() {
    // Aktiviere den "Generate Allure Report" Button
    var allureButton = document.getElementById('generate-allure-btn');
    allureButton.disabled = false;
    allureButton.style.backgroundColor = 'rgb(68, 152, 173)';
}
function disableAllureButton() {
    // Deaktiviere den "Generate Allure Report" Button
    var allureButton = document.getElementById('generate-allure-btn');
    allureButton.disabled = true;
    allureButton.style.backgroundColor = '#ccc';  // Grauer Hintergrund für deaktivierten Button
}
function emptyFolder() {
    var folderPath = 'allure-results';
    $.allure-results({
        url: '/empty_folder',  // Die Flask-Route zum Leeren des Ordners
        type: 'POST',
        data: { folder_path: folderPath },
        success: function(response) {
            console.log('Ordner erfolgreich geleert');
        },
        error: function(xhr, status, error) {
            console.error('Fehler beim Leeren des Ordners:', error);
        }
    });
}
function runSeleniumTests() {
    // AJAX-Anfrage senden, um die Tests auszuführen
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/run_selenium_tests", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4 && xhr.status === 200) {
            // Erfolgreiche Antwort erhalten
            showNotification("Selenium tests are running in a new terminal window.");
        }
    };
    xhr.send(JSON.stringify({}));
    enableAllureButton();
}

function showNotification(message) {
    // Benachrichtigung erstellen
    var notification = document.createElement('div');
    notification.textContent = message;
    notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4caf50; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999; width: 300px; height: 150px; display: flex; justify-content: center; align-items: center; text-align: center;';
    // Benachrichtigung zum Body hinzufügen
    document.body.appendChild(notification);

    // Nach 3 Sekunden die Benachrichtigung ausblenden
    setTimeout(function() {
        document.body.removeChild(notification);
    }, 3000);
}

document.getElementById('ok-button').addEventListener('click', onOkButtonClick);

function onOkButtonClick() {
    // Rufe die verschiedenen Funktionen auf
    disableAllureButton();
    emptyFolder();
}

function loadLogs() {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", "/get_logs", true);
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4) {
            var logContainer = document.getElementById("log-container");
            if (xhr.status === 200) {
                var response = JSON.parse(xhr.responseText);
                logContainer.innerText = response.log_content;
            } else {
                logContainer.innerText = "Error loading logs: " + xhr.status;
            }
        }
    };
    xhr.send();
}


function toggleMainContent(event) {
    var mainContentFrame = event.target.closest('.main-content-frame');
    var toggleArrow = mainContentFrame.querySelector('.toggle-arrow');
    
    if (mainContentFrame.classList.contains('show')) {
        mainContentFrame.classList.remove('show');
        toggleArrow.innerHTML = '&#x25BC;'; // Pfeil nach unten
    } else {
        mainContentFrame.classList.add('show');
        toggleArrow.innerHTML = '&#x25B2;'; // Pfeil nach oben
    }
}

document.querySelectorAll('.toggleButton').forEach(button => {
    button.addEventListener('click', toggleMainContent);
});
