
document.addEventListener('DOMContentLoaded', function () {
    var popupInput = document.getElementById('popup-input');
    var autocompleteContainer = document.getElementById('autocomplete-container');
    var operandsContainer = document.getElementById('operands-container');
    var operationsContainer = document.getElementById('operations-container');
    var editPopup = document.getElementById('edit-popup');

    // Initialisiere CodeMirror für Syntax-Highlighting
    var editor = CodeMirror.fromTextArea(popupInput, {
        lineNumbers: true,
        mode: "python",  // Python-ähnliches Highlighting
        theme: "monokai",  // Du kannst andere CodeMirror-Themen nutzen, wie 'monokai'
        autoCloseBrackets: true,
        matchBrackets: true,
        lint: true, // Linter aktivieren für Syntax-Fehlermeldungen
        gutters: ["CodeMirror-lint-markers"], // Platz für Linting-Fehler markieren
        extraKeys: { "Ctrl-Space": "autocomplete" }  // Aktiviert Auto-Completion
    });

    // Auto-Completion basierend auf eigenen Worten und Syntax (Operanden und Operatoren)
    editor.on("inputRead", function(cm, event) {
        if (!cm.state.completionActive && /* doesn't trigger another completion */ event.text.length > 0) {
            CodeMirror.commands.autocomplete(cm, null, { completeSingle: false });
        }
    });

    CodeMirror.commands.autocomplete = function(cm) {
        cm.showHint({
            hint: function(cm) {
                var cur = cm.getCursor();
                var token = cm.getTokenAt(cur);
                var start = token.start;
                var end = token.end;
                var word = token.string;
                var list = ['Item1', 'Item2', 'IF', 'THEN', 'ELSE', '+', '-'];  // Liste der Vorschläge
    
                return {
                    list: list,
                    from: CodeMirror.Pos(cur.line, start),
                    to: CodeMirror.Pos(cur.line, end)
                };
            }
        });
    };

    // Event listener for input changes
    editor.on('change', function (cm, change) {
        var inputText = editor.getValue(); // Holen Sie sich den Text aus dem Editor
        var operands = extractOperandsFromTable();
        var operations = Array.from(allowedOperators);

        updateAutocompleteSuggestions(operands, operations);
        autocompleteContainer.style.display = inputText.length > 0 ? 'flex' : 'none'; // Show or hide autocomplete container based on input
    });

    // Funktion zur Extraktion von Operanden aus der versteckten Tabelle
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

    // Funktion zur Aktualisierung der Auto-Completion-Vorschläge
    function updateAutocompleteSuggestions(operands, operations) {
        operandsContainer.innerHTML = '';
        operationsContainer.innerHTML = '';

        operands.forEach(function (operand) {
            var operandElement = document.createElement('div');
            operandElement.textContent = operand;
            operandElement.classList.add('suggestion');
            operandElement.addEventListener('click', function () {
                editor.replaceRange(operand.split(' | ')[0], editor.getCursor());
                clearAutocompleteSuggestions();
            });
            operandsContainer.appendChild(operandElement);
        });

        operations.forEach(function (operation) {
            var operationElement = document.createElement('div');
            operationElement.textContent = operation;
            operationElement.classList.add('suggestion');
            operationElement.addEventListener('click', function () {
                editor.replaceRange(operation, editor.getCursor());
                clearAutocompleteSuggestions();
            });
            operationsContainer.appendChild(operationElement);
        });
    }

    // Funktion zur Löschung der Auto-Completion-Vorschläge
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


CodeMirror.defineMode("customMode", function(config, parserConfig) {
    var keywords = /^(IF|THEN|ELSE|AND|OR)$/;
    var builtins = /^(Item\d+)$/;

    return {
        token: function(stream) {
            if (stream.match(keywords)) {
                return "keyword"; // Diese Klasse wird im Editor gestylt
            }
            if (stream.match(builtins)) {
                return "builtin"; // Diese Klasse wird im Editor gestylt
            }
            stream.next(); // Zum nächsten Zeichen im Stream wechseln
            return null;
        }
    };
});