// popup.js

// // Event listener to initialize the popup when the DOM is loaded
// document.addEventListener('DOMContentLoaded', initializePopup);

// // Event listener to handle input changes in the popup input field
// document.getElementById('popup-input').addEventListener('input', handleInputChange);

// // Function to initialize the popup
// function initializePopup() {
//     const cells = document.querySelectorAll('.editable');
//     cells.forEach(cell => cell.addEventListener('click', openPopup));
// }

// // Function to open the popup
// function openPopup() {
//     lastClickedCell = this;
//     popupInput.value = lastClickedCell.textContent;
//     popup.style.display = 'block';
// }

// // Function to close the popup
// function closePopup() {
//     popup.style.display = 'none';
// }

// // Function to save the edited text
// function saveEdit() {
//     const newText = popupInput.value;
//     if (validateText(newText)) {
//         lastClickedCell.textContent = newText;
//         closePopup();
//         saveTableToServer();
//     } else {
//         alert("Invalid text. Please enter a valid value.");
//     }
// }

// // Function to handle input changes in the popup input field
// function handleInputChange() {
//     const inputText = this.value;
//     document.getElementById('autocomplete-container').style.display = inputText.length > 0 ? 'flex' : 'none';
// }



document.addEventListener('DOMContentLoaded', function () {
    var popup = document.getElementById('edit-popup');
    var popupInput = document.getElementById('popup-input');
    var saveButton = document.getElementById('save-button');
    var cancelButton = document.getElementById('cancel-button');

    document.querySelectorAll('.editable').forEach(function (cell) {
        cell.addEventListener('click', function () {
            lastClickedCell = this;
            popupInput.value = lastClickedCell.textContent;
            popup.style.display = 'block';
        });
    });

    saveButton.addEventListener('click', function () {
        saveEdit();
    });

    cancelButton.addEventListener('click', function () {
        closePopup();
    });

    setupPopupDrag();
});

var lastClickedCell;
var popup = document.getElementById('edit-popup');
var popupInput = document.getElementById('popup-input');

function closePopup() {
    popup.style.display = 'none';
}

function saveEdit() {
    var newText = popupInput.value;
    if (validateText(newText)) {
        lastClickedCell.textContent = newText;
        closePopup();
        saveTableToServer();
    } else {
        alert("Invalid text. Please enter a valid value.");
    }
}

function setupPopupDrag() {
    var popup = document.getElementById('edit-popup');
    var isDragging = false;
    var offsetX = 0, offsetY = 0;

    popup.addEventListener('mousedown', function (e) {
        if (e.target === this || e.target.classList.contains('.drag-handle')) {
            isDragging = true;
            // Berechne den Offset zwischen dem Mauszeiger und der oberen linken Ecke des Popups
            var popupRect = popup.getBoundingClientRect();
            offsetX = e.clientX - popupRect.left;
            offsetY = e.clientY - popupRect.top;
            e.preventDefault(); // Verhindert das Standardverhalten

            // Füge Event-Listener für das Verschieben und Loslassen der Maus hinzu
            document.addEventListener('mousemove', onMouseMove);
            document.addEventListener('mouseup', onMouseUp);
        }
    });

    function onMouseMove(e) {
        if (!isDragging) return;

        // Berechne die neue Position unter Berücksichtigung des Offsets
        var newLeft = e.clientX - offsetX;
        var newTop = e.clientY - offsetY;

        // Stelle sicher, dass das Popup innerhalb des Viewports bleibt
        var viewportWidth = window.innerWidth;
        var viewportHeight = window.innerHeight;

        var popupWidth = popup.offsetWidth;
        var popupHeight = popup.offsetHeight;

        // Begrenze die neue Position
        newLeft = Math.max(0, Math.min(viewportWidth - popupWidth, newLeft));
        newTop = Math.max(0, Math.min(viewportHeight - popupHeight, newTop));

        // Setze die neue Position des Popups
        popup.style.left = newLeft + 'px';
        popup.style.top = newTop + 'px';
    }

    function onMouseUp() {
        isDragging = false;

        // Entferne die Event-Listener
        document.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseup', onMouseUp);
    }
}

// Initialisiere das Popup-Dragging, wenn das DOM vollständig geladen ist
document.addEventListener('DOMContentLoaded', function() {
    setupPopupDrag();
});