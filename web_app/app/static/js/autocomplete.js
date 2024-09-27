document.addEventListener('DOMContentLoaded', function () {
    var popupInput = document.getElementById('popup-input');
    var autocompleteContainer = document.getElementById('autocomplete-container');
    var operandsContainer = document.getElementById('operands-container');
    var operationsContainer = document.getElementById('operations-container');
    var editPopup = document.getElementById('edit-popup');

    // // Event listener for input changes
    // popupInput.addEventListener('input', function () {
    //     var inputText = this.value;
    //     var operands = extractOperandsFromTable();
    //     var operations = Array.from(allowedOperators);

    //     updateAutocompleteSuggestions(operands, operations);
    //     autocompleteContainer.style.display = inputText.length > 0 ? 'flex' : 'none'; // Show or hide autocomplete container based on input
    // });

    // Event listener for input changes
    editor.on('change', function () {
        var inputText = editor.getValue(); // Holen Sie sich den Text aus dem Editor
        var operands = extractOperandsFromTable();
        var operations = Array.from(allowedOperations);

        updateAutocompleteSuggestions(operands, operations);
        autocompleteContainer.style.display = inputText.length > 0 ? 'flex' : 'none'; // Show or hide autocomplete container based on input
    });

    // Function to extract operands from the hidden table
    function extractOperandsFromTable() {
        var operands = [];
        document.querySelectorAll('.hidden-div.table_item_defs tr').forEach(function (row) {
            var cells = row.querySelectorAll('td');
            if (cells.length > 4) {
                var operand = [
                    `Item${cells[0].textContent.trim()}`,
                    cells[1].textContent.trim(),
                    cells[2].textContent.trim(),
                    cells[4].textContent.trim()
                ].join(' | ');
                operands.push(operand);
            }
        });
        return operands;
    }

    // Function to update the autocomplete suggestions
    function updateAutocompleteSuggestions(operands, operations) {
        //operandsContainer.innerHTML = '';
        //operationsContainer.innerHTML = '';

        operands.forEach(function (operand) {
            var operandElement = document.createElement('div');
            operandElement.textContent = operand;
            operandElement.classList.add('suggestion');
            operandElement.addEventListener('click', function () {
                editor.replaceRange(operand.split(' | ')[0], editor.getCursor());
                //clearAutocompleteSuggestions();
            });
            operandsContainer.appendChild(operandElement);
        });

        operations.forEach(function (operation) {
            var operationElement = document.createElement('div');
            operationElement.textContent = operation;
            operationElement.classList.add('suggestion');
            operationElement.addEventListener('click', function () {
                editor.replaceRange(operation, editor.getCursor());
                //clearAutocompleteSuggestions();
            });
            operationsContainer.appendChild(operationElement);
        });
    }

    // Function to clear autocomplete suggestions
    function clearAutocompleteSuggestions() {
        operandsContainer.innerHTML = '';
        operationsContainer.innerHTML = '';
    }

    // Event listener to hide autocomplete container when clicking outside
    document.addEventListener('click', function (event) {
        var isClickInsideAutocomplete = autocompleteContainer.contains(event.target);
        var isClickInsidePopup = editPopup.contains(event.target);

        if (!isClickInsidePopup) {
            autocompleteContainer.style.display = 'none';
        }
    });
});

document.addEventListener('click', function(event) {
    var isClickInsideAutocomplete = document.getElementById('autocomplete-container').contains(event.target);
    var isClickInsideTextarea = document.getElementById('popup-input').contains(event.target);

    if (!isClickInsideAutocomplete && !isClickInsideTextarea) {
        document.getElementById('autocomplete-container').style.display = 'none'; // Hide suggestions
    }
});

// Additional code goes here
