const logicalOperations = ["undefined", "isSet", "itemSet", "allItemsSet", "countItemsSet", "meanOfItemsSet", "calcOfItemsSet", "if", "then", "else", "or", "and", "!", "!=", ">=", "<=", ">", "<", "not", "not-in", "in", "is", "is-not", "=="];
const mathematicalOperations = ["+", "-", "*", "/", "**", "%", "<<", ">>", "^", "~", "<>"];
const allowedOperators = new Set(logicalOperations.concat(mathematicalOperations));

function validateText(text) {
    const operandPattern = /"(.*?)"|Item\d+|\d+(\.\d+)?/;
    const operatorPattern = new RegExp(`(${Array.from(allowedOperators).map(op => op.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`);
    const tokenPattern = new RegExp(`(${operandPattern.source}|${operatorPattern.source}|[()])`, 'g');
    const tokens = text.match(tokenPattern);

    if (!tokens) {
        alert("Tokenization failed.");
        return false;
    }

    return validateExpression(tokens);
}

function validateExpression(tokens) {
    const operandPattern = /"(.*?)"|Item\d+|\d+(\.\d+)?/;
    let prevToken = null;
    let openParentheses = 0;

    for (let i = 0; i < tokens.length; i++) {
        const token = tokens[i];

        if (token === 'if') {
            const thenIndex = findMatchingToken(tokens, i + 1, 'then');
            const elseIndex = findMatchingToken(tokens, thenIndex + 1, 'else');
            if (thenIndex === -1 || elseIndex === -1) {
                alert("Missing 'then' or 'else' after 'if'.");
                return false;
            }

            const conditionTokens = tokens.slice(i + 1, thenIndex);
            const trueBranchTokens = tokens.slice(thenIndex + 1, elseIndex);
            const falseBranchTokens = tokens.slice(elseIndex + 1, findMatchingToken(tokens, elseIndex + 1, 'else'));

            if (!validateExpression(conditionTokens) || !validateExpression(trueBranchTokens) || !validateExpression(falseBranchTokens)) {
                return false;
            }

            i = elseIndex + 1;
        } else if (allowedOperators.has(token)) {
            if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
                alert(`Invalid operator: ${token}`);
                return false;
            }
        } else if (token.match(operandPattern)) {
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                alert(`Invalid operand: ${token}`);
                return false;
            }
        } else if (token === '(') {
            if (prevToken && (prevToken.match(operandPattern) || prevToken === ')')) {
                alert("Invalid opening parenthesis.");
                return false;
            }
            openParentheses++;
        } else if (token === ')') {
            if (allowedOperators.has(prevToken) || prevToken === null || prevToken === '(') {
                alert("Invalid closing parenthesis.");
                return false;
            }
            openParentheses--;
            if (openParentheses < 0) {
                alert("Too many closing parentheses.");
                return false;
            }
        } else {
            alert(`Unknown token: ${token}`);
            return false;
        }

        prevToken = token;
    }

    if (openParentheses !== 0) {
        alert("Unbalanced parentheses.");
        return false;
    }
    if (allowedOperators.has(prevToken)) {
        alert("Expression ends with an operator.");
        return false;
    }

    return true;
}

function findMatchingToken(tokens, startIndex, matchToken) {
    let openParentheses = 0;
    for (let i = startIndex; i < tokens.length; i++) {
        if (tokens[i] === '(') openParentheses++;
        if (tokens[i] === ')') openParentheses--;
        if (tokens[i] === matchToken && openParentheses === 0) {
            return i;
        }
    }
    return -1;
}
