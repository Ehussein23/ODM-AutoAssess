const logicalOperations = ["NULL", "IsItemSet", "AllItemSet", "IF", "THEN", "ELSE", "OR", "AND", "!", "!=", ">=", "<=", ">", "<", "NotIn", "IN", "NOT", "=="];
const mathematicalOperations = ["+", "-", "*", "/", "**", "%", "~"];
const allowedOperators = new Set(mathematicalOperations.concat(logicalOperations));

function validateText(text) {
    const operandPattern = /"(.*?)"|Item\d+|(-?\d+(\.\d+)?)/; // Text, Item, Zahlen
    const operatorPattern = new RegExp(`(${Array.from(allowedOperators).map(op => op.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`);
    const tokenPattern = new RegExp(`(${operandPattern.source}|${operatorPattern.source}|[()])`, 'g');
    const tokens = text.match(tokenPattern);

    if (!tokens) {
        alert("Tokenization failed. Please check your expression.");
        return false;
    }

    return validateExpression(tokens);
}

function validateExpression3(tokens) {
    const operandPattern = /"(.*?)"|Item\d+|(-?\d+(\.\d+)?)/;
    let prevToken = null;
    let openParentheses = 0;
    let warnings = [];

    for (let i = 0; i < tokens.length; i++) {
        const token = tokens[i];

        if (token.toUpperCase() === 'IF') {
            // Suche nach THEN und optional ELSE
            const thenIndex = findMatchingToken(tokens, i + 1, 'THEN');
            const elseIndex = findMatchingToken(tokens, thenIndex + 1, 'ELSE');

            // Validierung der IF-Bedingung, auch wenn THEN und ELSE fehlen
            if (thenIndex === -1 && elseIndex === -1) {
                const conditionTokens = tokens.slice(i + 1); // Rest als Bedingung
                if (!validateExpression(conditionTokens)) {
                    return false;
                }
                break; // Beende Validierung hier, wenn keine THEN/ELSE vorhanden
            }

            // Falls THEN und ELSE vorhanden sind
            const conditionTokens = tokens.slice(i + 1, thenIndex);
            const trueBranchTokens = tokens.slice(thenIndex + 1, elseIndex > thenIndex ? elseIndex : tokens.length);
            const falseBranchTokens = elseIndex !== -1 ? tokens.slice(elseIndex + 1) : [];

            if (!validateExpression(conditionTokens) || !validateExpression(trueBranchTokens) || (falseBranchTokens.length > 0 && !validateExpression(falseBranchTokens))) {
                return false;
            }

            i = elseIndex > thenIndex ? elseIndex + falseBranchTokens.length : thenIndex + trueBranchTokens.length; // Weiter nach ELSE oder THEN
        } else if (allowedOperators.has(token)) {
            // Überprüfe, ob zwei Operatoren hintereinander stehen
            if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
                warnings.push(`Invalid use of operator: '${token}'. Ensure operators are placed correctly.`);
            }
        } else if (token.match(operandPattern)) {
            // Überprüfe, ob zwei Operanden ohne Operator nebeneinander stehen
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                warnings.push(`Missing operator between operands near '${prevToken}' and '${token}'.`);
            }
        } else if (token === '(') {
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                alert("Invalid use of opening parenthesis.");
                return false;
            }
            openParentheses++;
        } else if (token === ')') {
            if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
                alert("Invalid use of closing parenthesis.");
                return false;
            }
            openParentheses--;
            if (openParentheses < 0) {
                alert("Too many closing parentheses.");
                return false;
            }
        } else {
            alert(`Unknown token detected: ${token}`);
            return false;
        }

        prevToken = token;
    }

    // Überprüfe auf ausgeglichene Klammern
    if (openParentheses !== 0) {
        alert("Unbalanced parentheses detected.");
        return false;
    }

    // Überprüfe, ob der Ausdruck mit einem Operator endet, außer in speziellen Fällen (wie boolesche Ausdrücke)
    if (allowedOperators.has(prevToken) && prevToken !== 'ELSE') {
        alert("Expression ends with an operator.");
        return false;
    }

    if (warnings.length > 0) {
        console.warn("Warnings found in the expression:\n" + warnings.join("\n"));
        return false;
    }

    return true;
}

// Hilfsfunktion, um THEN oder ELSE zu finden
function findMatchingToken(tokens, startIndex, keyword) {
    for (let i = startIndex; i < tokens.length; i++) {
        if (tokens[i].toUpperCase() === keyword.toUpperCase()) {
            return i;
        }
    }
    return -1;
}


function validateExpression(expression) {
    fetch('/validate_expression', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ expression: expression })
    })
    .then(response => response.json())
    .then(data => {
        if (data.valid) {
            console.log("Expression is valid");
        } else {
            console.error("Error: ", data.error);
            // Hier kannst du eine visuelle Warnung oder einen Tooltip im Editor anzeigen
        }
    });
}

// Bei jeder Änderung des Editors
editor.on("change", function(instance, changeObj) {
    validateExpression(instance.getValue());
});
