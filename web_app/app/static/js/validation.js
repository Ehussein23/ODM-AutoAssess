// Definiere die verschiedenen Operationen
const functionOperations = ["isItemSet ()"]; // Funktionsaufrufe wie isItemSet
const logicalOperations = ["if", "else", "or", "and", "!", "!=", ">=", "<=", ">", "<", "in", "not", "=="];
const mathematicalOperations = ["+", "-", "*", "/", "**", "%", "~"];
const allowedOperations = new Set(mathematicalOperations.concat(logicalOperations).concat(functionOperations));

// Funktion zur Erkennung von Funktionsaufrufen (z.B. 'isItemSet')
function isFunctionCall(token) {
    return functionOperations.includes(token);
}

// Funktion zur Textvalidierung
function validateText(text) {
    const operandPattern = /"(.*?)"|Item\d+|(-?\d+(\.\d+)?)/; // Text, Item, Zahlen
    const operatorPattern = new RegExp(`(${Array.from(allowedOperations).map(op => op.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`);
    const tokenPattern = new RegExp(`(${operandPattern.source}|${operatorPattern.source}|[(),:])`, 'g'); // Beachte `:` im Pattern
    const tokens = text.match(tokenPattern);

    if (!tokens) {
        alert("Tokenization failed. Please check your expression.");
        return false;
    }

    return validateExpression(tokens);
}

// Hilfsfunktion zur Validierung des Ausdrucks
function validateExpression(tokens) {
    const operandPattern = /"(.*?)"|Item\d+|(-?\d+(\.\d+)?)/;
    let prevToken = null;
    let openParentheses = 0;
    let warnings = [];
    let ifElseDepth = 0;
    let expectingColon = false;

    for (let i = 0; i < tokens.length; i++) {
        const token = tokens[i];

        // Überprüfung auf korrektes "if" und "else" in Kleinbuchstaben mit Doppelpunkt
        if (token.toLowerCase() === 'if') {
            ifElseDepth++;

            if (tokens[i + 1] !== '(') {
                alert(`Expected '(' after 'if' at token index ${i}.`);
                return false;
            }

            const closingParenIndex = findMatchingClosingParen(tokens, i + 1);
            if (closingParenIndex === -1) {
                alert(`Missing closing parenthesis for 'if' condition at token index ${i}.`);
                return false;
            }

            if (tokens[closingParenIndex + 1] !== ':') {
                alert(`Expected ':' after 'if (condition)' at token index ${closingParenIndex + 1}.`);
                return false;
            }

            const conditionTokens = tokens.slice(i + 2, closingParenIndex);
            if (!validateExpression(conditionTokens)) {
                return false;
            }

            const statementTokens = tokens.slice(closingParenIndex + 2);
            if (!validateExpression(statementTokens)) {
                return false;
            }

            expectingColon = false;
            i = closingParenIndex + statementTokens.length;
            ifElseDepth--;
        } else if (token.toLowerCase() === 'else') {
            ifElseDepth++;

            if (tokens[i + 1] !== ':') {
                alert(`Expected ':' after 'else' at token index ${i + 1}.`);
                return false;
            }

            const elseStatementTokens = tokens.slice(i + 2);
            if (!validateExpression(elseStatementTokens)) {
                return false;
            }

            expectingColon = false;
            i += elseStatementTokens.length;
            ifElseDepth--;
        } else if (isFunctionCall(token)) {
            // Funktionsaufrufe wie isItemSet
            if (tokens[i + 1] !== '(') {
                alert(`Expected '(' after function call '${token}' at token index ${i}.`);
                return false;
            }

            const closingParenIndex = findMatchingClosingParen(tokens, i + 1);
            if (closingParenIndex === -1) {
                alert(`Missing closing parenthesis for function '${token}' at token index ${i}.`);
                return false;
            }

            // Funktionsparameter validieren (zwischen den Klammern)
            const functionParams = tokens.slice(i + 2, closingParenIndex);
            if (!validateFunctionParams(functionParams)) {
                alert(`Invalid function parameters for '${token}' at token index ${i}.`);
                return false;
            }

            i = closingParenIndex; // Überspringe Funktionsparameter und schließende Klammer
        } else if (allowedOperations.has(token)) {
            if (allowedOperations.has(prevToken) || prevToken === null || prevToken === '(') {
                alert(`Invalid use of operator '${token}' at token index ${i}. Ensure operators are placed correctly.`);
                return false;
            }
        } else if (token.match(operandPattern)) {
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                alert(`Missing operator between operands near '${prevToken}' and '${token}' at token index ${i}.`);
                return false;
            }
        } else if (token === '(') {
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                alert(`Invalid use of opening parenthesis at token index ${i}.`);
                return false;
            }
            openParentheses++;
        } else if (token === ')') {
            if (allowedOperations.has(prevToken) || prevToken === null || prevToken === '(') {
                alert(`Invalid use of closing parenthesis at token index ${i}.`);
                return false;
            }
            openParentheses--;
            if (openParentheses < 0) {
                alert(`Too many closing parentheses at token index ${i}.`);
                return false;
            }
        } else if (token === ':') {
            if (!expectingColon) {
                alert(`Unexpected ':' at token index ${i}.`);
                return false;
            }
        } else if (token === ',') {
            if (prevToken === null || prevToken === '(' || allowedOperations.has(prevToken)) {
                alert(`Unexpected comma at token index ${i}.`);
                return false;
            }
        } else {
            alert(`Unknown token detected: '${token}' at token index ${i}.`);
            return false;
        }

        prevToken = token;
    }

    if (openParentheses !== 0) {
        alert("Unbalanced parentheses detected.");
        return false;
    }

    if (allowedOperations.has(prevToken) && prevToken !== 'else') {
        alert("Expression ends with an operator.");
        return false;
    }

    if (warnings.length > 0) {
        console.warn("Warnings found in the expression:\n" + warnings.join("\n"));
    }

    return true;
}

// // Hilfsfunktion zur Validierung von Funktionsparametern
// function validateFunctionParams(params) {
//     if (params.length === 0) return false; // Keine Parameter

//     let inParams = false; // Parameter-Liste
//     for (let param of params) {
//         param = param.trim(); // Leerzeichen entfernen

//         // Zulässige Parameter: Items oder Zahlen
//         if (!param.match(/^Item\d+$/) && !param.match(/^-?\d+(\.\d+)?$/)) {
//             return false; // Ungültiger Parameter
//         }

//         inParams = true;
//     }

//     return inParams;
// }

function validateFunctionParams(params) {
    // Die Parameter sollten hier bereits getrennt und als Array übergeben werden
    if (params.length === 0) return false; // Keine Parameter
    for (let param of params) {
        // Validierung von Funktionsparametern: Erlaube sowohl Items als auch Zahlen
        if (!param.match(/^Item\d+$/) && !param.match(/^-?\d+(\.\d+)?$/) && !param.match(/^".*"$/)) {
            return false; // Ungültiger Parameter
        }
    }
    return true;
}

// Hilfsfunktion, um die schließende Klammer für Funktionsaufrufe zu finden
function findMatchingClosingParen(tokens, startIndex) {
    let openParens = 0;

    for (let i = startIndex; i < tokens.length; i++) {
        if (tokens[i] === '(') {
            openParens++;
        } else if (tokens[i] === ')') {
            openParens--;
            if (openParens === 0) {
                return i; // Rückgabe des Index der schließenden Klammer
            }
        }
    }

    return -1; // Schließende Klammer nicht gefunden
}



//var str = "if ( Item1+Item2 > Item4): 1 else 0 "
//validateText (str)