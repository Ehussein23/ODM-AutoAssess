
// // formal expression editor 
// var lastClickedCell;
// var popup = document.getElementById('edit-popup');
// var popupInput = document.getElementById('popup-input');

// document.addEventListener('DOMContentLoaded', function () {
//     var cells = document.querySelectorAll('.editable');
//     cells.forEach(function (cell) {
//         cell.addEventListener('click', function () {
//             lastClickedCell = this;
//             var currentText = lastClickedCell.textContent;
//             popupInput.value = currentText;
//             popup.style.display = 'block';
//         });
//     });
// });

// function closePopup() {
//     popup.style.display = 'none';
// }

// function saveEdit() {
//     var newText = popupInput.value;
//     if (validateText(newText)) {
//         lastClickedCell.textContent = newText;
//         closePopup();
//         saveTableToServer();
//     } else {
//         alert("Invalid text. Please enter a valid value.");
//     }
// }


// // Globale Konstanten für zugelassene Operatoren
// const logicalOperations = ["NULL", "isItemSet", "allItemsSet", "meanOfItems", "calcOfItemsSet", "if", ":", "else", "or", "and", "!", "!=", ">=", "<=", ">", "<", "notIn", "in", "isNot", "=="];
// const mathematicalOperations = ["+", "-", "*", "/", "**", "%", "^", "~"];
// const allowedOperators = new Set(logicalOperations.concat(mathematicalOperations));

// function validateText(text) {
//     // Tokenisierung: Extrahieren von Operanden, Operatoren und Zahlen
//     const operandPattern = /"(.*?)"|Item\d+|\d+(\.\d+)?/;
//     const operatorPattern = new RegExp(`(${Array.from(allowedOperators).map(op => op.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`);
//     const tokenPattern = new RegExp(`(${operandPattern.source}|${operatorPattern.source}|[()])`, 'g');
//     const tokens = text.match(tokenPattern);

//     if (!tokens) {
//         alert("Tokenisierung fehlgeschlagen.");
//         return false;
//     }

//     const result = validateExpression(tokens);
//     if (!result) {
//         alert("Ausdruck ist ungültig.");
//     }
//     return result;
// }

// function validateExpression(tokens) {
//     const operandPattern = /"(.*?)"|Item\d+|\d+(\.\d+)?/;
//     let prevToken = null;
//     let openParentheses = 0;

//     for (let i = 0; i < tokens.length; i++) {
//         const token = tokens[i];

//         if (token === 'if') {
//             const thenIndex = findMatchingToken(tokens, i + 1, 'then');
//             const elseIndex = findMatchingToken(tokens, thenIndex + 1, 'else');
//             if (thenIndex === -1 || elseIndex === -1) {
//                 alert("Fehlende 'then' oder 'else' nach 'if'.");
//                 return false;
//             }

//             const conditionTokens = tokens.slice(i + 1, thenIndex);
//             const trueBranchTokens = tokens.slice(thenIndex + 1, elseIndex);
//             const falseBranchTokens = tokens.slice(elseIndex + 1, findMatchingToken(tokens, elseIndex + 1, 'else'));

//             if (!validateExpression(conditionTokens) || !validateExpression(trueBranchTokens) || !validateExpression(falseBranchTokens)) {
//                 return false;
//             }

//             i = elseIndex + 1;  // Skip the validated tokens
//         } else if (allowedOperators.has(token)) {
//             if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
//                 alert(`Ungültiger Operator: ${token}`);
//                 return false;
//             }
//         } else if (token.match(operandPattern)) {
//             if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
//                 alert(`Ungültiger Operand: ${token}`);
//                 return false;
//             }
//         } else if (token === '(') {
//             if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
//                 alert("Ungültige öffnende Klammer.");
//                 return false;
//             }
//             openParentheses++;
//         } else if (token === ')') {
//             if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
//                 alert("Ungültige schließende Klammer.");
//                 return false;
//             }
//             openParentheses--;
//             if (openParentheses < 0) {
//                 alert("Zu viele schließende Klammern.");
//                 return false;
//             }
//         } else {
//             alert(`Unbekanntes Token: ${token}`);
//             return false;
//         }

//         prevToken = token;
//     }

//     if (openParentheses !== 0 ) {
//         alert("Klammern unausgeglichen");
//         return false;
//     }
//     if (allowedOperators.has(prevToken)) {
//         alert("Ausdruck endet mit einem Operator.");
//         return false;
//     }

//     return true;
// }

// function findMatchingToken(tokens, startIndex, matchToken) {
//     let openParentheses = 0;
//     for (let i = startIndex; i < tokens.length; i++) {
//         if (tokens[i] === '(') openParentheses++;
//         if (tokens[i] === ')') openParentheses--;
//         //alert(`Current Token: ${tokens[i]}, openParentheses: ${openParentheses}`); // Print current token and openParentheses count
//         if (tokens[i] === matchToken && openParentheses === 0) {
//             alert(`Current Token: ${tokens[i]}, openParentheses: ${openParentheses}`);
//             return i;
//         }
//     }
//     return -1;
// }


// function saveTableToServer() {
//     var methodTableData = [];
//     var conditionTableData = [];

//     // Select and iterate through method table rows
//     var methodTableRows = document.querySelectorAll('.method-defs-frame table tr');
//     methodTableRows.forEach(function(row) {
//         var rowData = [];
//         row.querySelectorAll('td').forEach(function(cell) {
//             rowData.push(cell.textContent.trim());
//         });
//         if (rowData.length > 0) {
//             methodTableData.push(rowData);
//         }
//     });

//     // Select and iterate through condition table rows
//     var conditionTableRows = document.querySelectorAll('.condition-defs-frame table tr');
//     conditionTableRows.forEach(function(row) {
//         var rowData = [];
//         row.querySelectorAll('td').forEach(function(cell) {
//             rowData.push(cell.textContent.trim());
//         });
//         if (rowData.length > 0) {
//             conditionTableData.push(rowData);
//         }
//     });

//     // Map method table data to objects
//     var methodDataObjects = methodTableData.map(function(row) {
//         return {
//             "Item": row[0],
//             "OID": row[1],
//             "Name": row[2],
//             "Type": row[3],
//             "Description": row[4],
//             "FormalExpression": row[5],
//             "InUseStatus": row[6]
//         };
//     });

//     // Map condition table data to objects
//     var conditionDataObjects = conditionTableData.map(function(row) {
//         return {
//             "Item": row[0],
//             "OID": row[1],
//             "Name": row[2],
//             "Description": row[3],
//             "FormalExpression": row[4],
//             "InUseStatus": row[5]
//         };
//     });

//     // Send methodTableData and conditionTableData to the server
//     var xhr = new XMLHttpRequest();
//     xhr.open("POST", "/update_formal_expression", true);
//     xhr.setRequestHeader("Content-Type", "application/json;charset=UTF-8");
//     xhr.onreadystatechange = function() {
//         if (xhr.readyState == 4) {
//             if (xhr.status == 200) {
//                 console.log("Table data saved successfully.");
//             } else {
//                 console.error("Error saving table data:", xhr.statusText);
//             }
//         }
//     };
//     xhr.send(JSON.stringify({methodTable: methodDataObjects, conditionTable: conditionDataObjects}));
// }



// //popup  movement  
// document.addEventListener('DOMContentLoaded', function() {
//     var popup = document.querySelector('.popup');
//     var isDragging = false;
//     var offsetX = 0, offsetY = 0;

//     popup.addEventListener('mousedown', function(e) {
//         // Check if the target is the popup or a specified drag handle within the popup
//         if (e.target === this || e.target.classList.contains('drag-handle')) {
//             isDragging = true;
//             offsetX = e.clientX - (popup.getBoundingClientRect().left + window.scrollX);
//             offsetY = e.clientY - (popup.getBoundingClientRect().top + window.scrollY);
//             document.addEventListener('mousemove', onMouseMove);
//             document.addEventListener('mouseup', onMouseUp);
//         }
//     });

//     function onMouseMove(e) {
//         if (!isDragging) return;
//         var newLeft = e.clientX - offsetX + window.scrollX;
//         var newTop = e.clientY - offsetY + window.scrollY;

//         // Update the popup's position
//         popup.style.left = newLeft + 'px';
//         popup.style.top = newTop + 'px';
//     }

//     function onMouseUp() {
//         isDragging = false;
//         document.removeEventListener('mousemove', onMouseMove);
//         document.removeEventListener('mouseup', onMouseUp);
//     }
// });

// document.getElementById('popup-input').addEventListener('input', function() {
//     var inputText = this.value;
//     if(inputText.length > 0) {
//         document.getElementById('autocomplete-container').style.display = 'flex';
//     } else {
//         document.getElementById('autocomplete-container').style.display = 'none';
//     }
// });

// // Event-Listener, um zu überprüfen, ob außerhalb des Containers geklickt wurde
// document.addEventListener('click', function(event) {
//     var isClickInsideAutocomplete = document.getElementById('autocomplete-container').contains(event.target);
//     var isClickInsideTextarea = document.getElementById('popup-input').contains(event.target);

//     if (!isClickInsideAutocomplete && !isClickInsideTextarea) {
//         // Klick erfolgte außerhalb des Containers und des textarea-Elements
//         document.getElementById('autocomplete-container').style.display = 'none';
//     }
// });

// //autocomplete
// // document.getElementById('popup-input').addEventListener('input', function() {
// //     var input = this.value;

// //     // Auslesen der Inhalte der Zellen aus der Tabelle .table_item_defs
// //     var hiddenTableRows = document.querySelectorAll('.hidden-div.table_item_defs tr');
// //     var operands = [];

// //     hiddenTableRows.forEach(function(row) {
// //         var cells = row.querySelectorAll('td');
// //         if (cells.length >= 5) { // Ensure there are at least 4 cells
// //             var operand = [
// //                 `Item${cells[0].textContent.trim()}`,
// //                 cells[1].textContent.trim(),
// //                 cells[2].textContent.trim(),
// //                 cells[4].textContent.trim(),
// //             ].join(` | `);
// //             operands.push(operand);
// //         }
// //     });
 
// //     var operations = Array.from(allowedOperators);

// //     // Bereiten Sie die Container für Operanden und Operationen vor
// //     var operandsContainer = document.getElementById('operands-container');
// //     var operationsContainer = document.getElementById('operations-container');
// //     operandsContainer.innerHTML = ''; // Löschen Sie vorherige Operanden-Vorschläge
// //     operationsContainer.innerHTML = ''; // Löschen Sie vorherige Operations-Vorschläge

// //     // Fügen Sie Operanden-Vorschläge hinzu
// //     operands.forEach(function(operand) {
// //         var operandElement = document.createElement('div');
// //         operandElement.textContent = operand;
// //         operandElement.classList.add('suggestion');
        
// //         operandElement.addEventListener('click', function() {
// //             document.getElementById('popup-input').value += operand.split(' | ')[0]; // Add only the first cell of the operand to the current input
// //             operandsContainer.innerHTML = ''; // Optional: Clear the suggestions after one is selected
// //             operationsContainer.innerHTML = ''; // Optional: Clear the suggestions after one is selected
// //         });

// //         operandsContainer.appendChild(operandElement);
// //     });

// //     // Fügen Sie Operations-Vorschläge hinzu
// //     operations.forEach(function(operation) {
// //         var operationElement = document.createElement('div');
// //         operationElement.textContent = operation;
// //         operationElement.classList.add('suggestion');
        
// //         operationElement.addEventListener('click', function() {
// //             document.getElementById('popup-input').value += operation; // Fügen Sie die Operation zur aktuellen Eingabe hinzu
// //             operandsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
// //             operationsContainer.innerHTML = ''; // Optional: Löschen Sie die Vorschläge, nachdem einer ausgewählt wurde
// //         });

// //         operationsContainer.appendChild(operationElement);
// //     });
// // });

// document.getElementById('recalculate-button').addEventListener('click', function() {
//     fetch('/recalculate_test_cases', {
//         method: 'POST',
//         headers: {
//             'Content-Type': 'application/json',
//         },
//     })
//     .then(response => response.json())
//     .then(data => {
//         if (data.status === "success") {
//             document.getElementById('newtestcases-frame').innerHTML = data.new_test_cases_html;
//         } else {
//             console.error("Error:", data.message);
//         }
//     })
//     .catch((error) => {
//         console.error("Error:", error);
//     });
// });

