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


// formal expression editor 
var lastClickedCell;
var popup = document.getElementById('edit-popup');
var popupInput = document.getElementById('popup-input');

document.addEventListener('DOMContentLoaded', function () {
    var cells = document.querySelectorAll('.editable');
    cells.forEach(function (cell) {
        cell.addEventListener('click', function () {
            lastClickedCell = this;
            var currentText = lastClickedCell.textContent;
            popupInput.value = currentText;
            popup.style.display = 'block';
        });
    });
});

function closePopup() {
    popup.style.display = 'none';
}

function saveEdit() {
    var newText = popupInput.value;
    lastClickedCell.textContent = newText;
    closePopup();
    saveTableToServer();
}

function saveTableToServer() {
    var methodTableData = [];
    var conditionTableData = [];

    // Select and iterate through method table rows
    var methodTableRows = document.querySelectorAll('.method-defs-frame table tr');
    methodTableRows.forEach(function(row) {
        var rowData = [];
        row.querySelectorAll('td').forEach(function(cell) {
            rowData.push(cell.textContent.trim());
        });
        if (rowData.length > 0) {
            methodTableData.push(rowData);
        }
    });

    // Select and iterate through condition table rows
    var conditionTableRows = document.querySelectorAll('.condition-defs-frame table tr');
    conditionTableRows.forEach(function(row) {
        var rowData = [];
        row.querySelectorAll('td').forEach(function(cell) {
            rowData.push(cell.textContent.trim());
        });
        if (rowData.length > 0) {
            conditionTableData.push(rowData);
        }
    });

    // Send methodTableData and conditionTableData to the server
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/update_formal_expression", true);
    xhr.setRequestHeader("Content-Type", "application/json;charset=UTF-8");
    xhr.onreadystatechange = function() {
        if (xhr.readyState == 4) {
            if (xhr.status == 200) {
                console.log("Table data saved successfully.");
            } else {
                console.error("Error saving table data:", xhr.statusText);
            }
        }
    };
    xhr.send(JSON.stringify({methodTable: methodTableData, conditionTable: conditionTableData}));
}



//popup
document.addEventListener('DOMContentLoaded', function() {
    var popup = document.querySelector('.popup');
    var isDragging = false;
    var offsetX = 0, offsetY = 0;

    popup.addEventListener('mousedown', function(e) {
        // Check if the target is the popup or a specified drag handle within the popup
        if (e.target === this || e.target.classList.contains('drag-handle')) {
            isDragging = true;
            offsetX = e.clientX - (popup.getBoundingClientRect().left + window.scrollX);
            offsetY = e.clientY - (popup.getBoundingClientRect().top + window.scrollY);
            document.addEventListener('mousemove', onMouseMove);
            document.addEventListener('mouseup', onMouseUp);
        }
    });

    function onMouseMove(e) {
        if (!isDragging) return;
        var newLeft = e.clientX - offsetX + window.scrollX;
        var newTop = e.clientY - offsetY + window.scrollY;

        // Update the popup's position
        popup.style.left = newLeft + 'px';
        popup.style.top = newTop + 'px';
    }

    function onMouseUp() {
        isDragging = false;
        document.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseup', onMouseUp);
    }
});

//autocomplete
document.getElementById('popup-input').addEventListener('input', function() {
    var input = this.value;

    // Auslesen der Inhalte der Zellen aus der Tabelle .table_item_defs
    var hiddenTableRows = document.querySelectorAll('.hidden-div.table_item_defs tr');
    var operands = [];

    hiddenTableRows.forEach(function(row) {
        var cells = row.querySelectorAll('td');
        if (cells.length >= 5) { // Ensure there are at least 4 cells
            var operand = [
                cells[0].textContent.trim(),
                cells[1].textContent.trim(),
                cells[2].textContent.trim(),
                cells[4].textContent.trim(),
            ].join(` | `);
            operands.push(operand);
        }
    });

    // hiddenTableRows.forEach(function(row) {
    //     var cells = row.querySelectorAll('td');
    //     var operand = Array.from(cells).slice(0, 5).map(cell => cell.textContent.trim()).join(' <b>|</b> ');
    //     //var operand = [cells[0], cells[1], cells[3]].map(cell => cell.textContent.trim()).join(', ');
    //     operands.push(operand);
    // });

    var operations = ["undefined", "isSet", "itemSet", "allItemsSet","countItemsSet", "meanOfItemsSet", "calcOfItemsSet","if", "else", "or",
        '!', '!=', '>=', '<=', '>', '<', '&&', '||', '+', '-', '*', '/', '**',  "OR", "AND", "not", "not in", "in", 
        '%', '<<', '>>', '&', '|', '^', '~', '==', '!=', '<>', '?','in', 'not in', "and", '(', ')', '=', 'is', 'is not'];

    // Bereiten Sie die Container für Operanden und Operationen vor
    var operandsContainer = document.getElementById('operands-container');
    var operationsContainer = document.getElementById('operations-container');
    operandsContainer.innerHTML = ''; // Löschen Sie vorherige Operanden-Vorschläge
    operationsContainer.innerHTML = ''; // Löschen Sie vorherige Operations-Vorschläge

    // Fügen Sie Operanden-Vorschläge hinzu
    operands.forEach(function(operand) {
        var operandElement = document.createElement('div');
        operandElement.textContent = operand;
        operandElement.classList.add('suggestion');
        
        operandElement.addEventListener('click', function() {
            document.getElementById('popup-input').value += operand; // Fügen Sie den Operand zur aktuellen Eingabe hinzu
            operandsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
            operationsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
        });

        operandsContainer.appendChild(operandElement);
    });

    // Fügen Sie Operations-Vorschläge hinzu
    operations.forEach(function(operation) {
        var operationElement = document.createElement('div');
        operationElement.textContent = operation;
        operationElement.classList.add('suggestion');
        
        operationElement.addEventListener('click', function() {
            document.getElementById('popup-input').value += operation; // Fügen Sie die Operation zur aktuellen Eingabe hinzu
            operandsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
            operationsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
        });

        operationsContainer.appendChild(operationElement);
    });
});


document.getElementById('popup-input').addEventListener('input', function() {
    var inputText = this.value;
    if(inputText.length > 0) {
        document.getElementById('autocomplete-container').style.display = 'flex';
    } else {
        document.getElementById('autocomplete-container').style.display = 'none';
    }
});

// Event-Listener, um zu überprüfen, ob außerhalb des Containers geklickt wurde
document.addEventListener('click', function(event) {
    var isClickInsideAutocomplete = document.getElementById('autocomplete-container').contains(event.target);
    var isClickInsideTextarea = document.getElementById('popup-input').contains(event.target);

    if (!isClickInsideAutocomplete && !isClickInsideTextarea) {
        // Klick erfolgte außerhalb des Containers und des textarea-Elements
        document.getElementById('autocomplete-container').style.display = 'none';
    }
});