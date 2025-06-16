// Erweiterte Validierungslogik für ODM-Expressions
export class ExpressionValidator {
  constructor() {
    this.logicalOperators = new Set(['and', 'or', 'not', '==', '!=', '>=', '<=', '>', '<', 'in']);
    this.mathematicalOperators = new Set(['+', '-', '*', '/', '**', '%']);
    this.functions = new Set(['isSet', 'isItemSet']);
    this.keywords = new Set(['if', 'else']);
    
    this.allOperators = new Set([
      ...this.logicalOperators,
      ...this.mathematicalOperators,
      ...this.functions,
      ...this.keywords
    ]);
  }
  
  validate(expression) {
    if (!expression || !expression.trim()) {
      return { isValid: true, errors: [] };
    }
    
    const errors = [];
    
    try {
      const tokens = this.tokenize(expression);
      if (!tokens) {
        errors.push('Tokenisierung fehlgeschlagen');
        return { isValid: false, errors };
      }
      
      // Führe verschiedene Validierungen durch
      const validations = [
        () => this.validateSyntax(tokens),
        () => this.validateParentheses(tokens),
        () => this.validateOperators(tokens),
        () => this.validateFunctions(tokens),
        () => this.validateItemReferences(tokens),
        () => this.validateIfElseStructure(tokens)
      ];
      
      for (const validation of validations) {
        const result = validation();
        if (result !== true) {
          errors.push(result);
        }
      }
      
    } catch (error) {
      errors.push(`Validierungsfehler: ${error.message}`);
    }
    
    return {
      isValid: errors.length === 0,
      errors
    };
  }
  
  tokenize(expression) {
    // Patterns für verschiedene Token-Typen
    const patterns = {
      itemRef: /F\.\d+-IG\.\d+-I\.\d+/g,
      string: /"[^"]*"/g,
      number: /\d+(\.\d+)?/g,
      operator: /(==|!=|>=|<=|\*\*|and|or|not|if|else|isSet|isItemSet|[+\-*/%><!():?,:;])/g,
      identifier: /[a-zA-Z_][a-zA-Z0-9_]*/g
    };
    
    const tokens = [];
    const matches = [];
    
    // Sammle alle Matches mit ihren Positionen
    for (const [type, pattern] of Object.entries(patterns)) {
      let match;
      while ((match = pattern.exec(expression)) !== null) {
        matches.push({
          type,
          value: match[0],
          start: match.index,
          end: match.index + match[0].length
        });
      }
    }
    
    // Sortiere nach Position und entferne Überlappungen
    matches.sort((a, b) => a.start - b.start);
    
    let lastEnd = 0;
    for (const match of matches) {
      if (match.start >= lastEnd) {
        tokens.push(match.value);
        lastEnd = match.end;
      }
    }
    
    return tokens;
  }
  
  validateSyntax(tokens) {
    // Grundlegende Syntax-Validierung
    if (tokens.length === 0) return true;
    
    // Prüfe auf unbekannte Tokens
    for (const token of tokens) {
      if (!this.isValidToken(token)) {
        return `Unbekanntes Token: '${token}'`;
      }
    }
    
    return true;
  }
  
  validateParentheses(tokens) {
    let depth = 0;
    const stack = [];
    
    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i];
      
      if (token === '(') {
        depth++;
        stack.push({ token, position: i });
      } else if (token === ')') {
        depth--;
        if (depth < 0) {
          return `Schließende Klammer ohne öffnende Klammer an Position ${i}`;
        }
        stack.pop();
      }
    }
    
    if (depth > 0) {
      const unclosed = stack[stack.length - 1];
      return `Ungeschlossene Klammer an Position ${unclosed.position}`;
    }
    
    return true;
  }
  
  validateOperators(tokens) {
    const binaryOps = ['==', '!=', '>=', '<=', '>', '<', '+', '-', '*', '/', '**', '%', 'and', 'or'];
    const unaryOps = ['not'];
    
    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i];
      
      if (binaryOps.includes(token)) {
        // Binäre Operatoren brauchen Operanden auf beiden Seiten
        if (i === 0 || i === tokens.length - 1) {
          return `Binärer Operator '${token}' benötigt Operanden auf beiden Seiten`;
        }
        
        const prev = tokens[i - 1];
        const next = tokens[i + 1];
        
        if (binaryOps.includes(prev) || binaryOps.includes(next)) {
          return `Ungültige Operatorfolge bei '${token}'`;
        }
      }
      
      if (unaryOps.includes(token)) {
        // Unäre Operatoren brauchen einen Operanden danach
        if (i === tokens.length - 1) {
          return `Unärer Operator '${token}' benötigt einen Operanden`;
        }
      }
    }
    
    return true;
  }
  
  validateFunctions(tokens) {
    const functions = ['isSet', 'isItemSet'];
    
    for (let i = 0; i < tokens.length; i++) {
      const token = tokens[i];
      
      if (functions.includes(token)) {
        // Funktionen müssen von Klammern gefolgt werden
        if (i + 1 >= tokens.length || tokens[i + 1] !== '(') {
          return `Funktion '${token}' muss von öffnender Klammer gefolgt werden`;
        }
        
        // Finde die schließende Klammer und validiere Parameter
        const closingIndex = this.findMatchingParen(tokens, i + 1);
        if (closingIndex === -1) {
          return `Fehlende schließende Klammer für Funktion '${token}'`;
        }
        
        const params = tokens.slice(i + 2, closingIndex);
        if (!this.validateFunctionParams(token, params)) {
          return `Ungültige Parameter für Funktion '${token}'`;
        }
      }
    }
    
    return true;
  }
  
  validateItemReferences(tokens) {
    const itemPattern = /^F\.\d+-IG\.\d+-I\.\d+$/;
    
    for (const token of tokens) {
      if (token.startsWith('F.') && !itemPattern.test(token)) {
        return `Ungültige Item-Referenz: '${token}'. Erwartetes Format: F.X-IG.Y-I.Z`;
      }
    }
    
    return true;
  }
  
  validateIfElseStructure(tokens) {
    // Validiere if-else Strukturen
    for (let i = 0; i < tokens.length; i++) {
      if (tokens[i] === 'if') {
        // if muss von einer Bedingung in Klammern gefolgt werden
        if (i + 1 >= tokens.length || tokens[i + 1] !== '(') {
          return `'if' muss von einer Bedingung in Klammern gefolgt werden`;
        }
        
        const closingIndex = this.findMatchingParen(tokens, i + 1);
        if (closingIndex === -1) {
          return `Fehlende schließende Klammer für 'if'-Bedingung`;
        }
        
        // Nach der schließenden Klammer muss ein ':' kommen
        if (closingIndex + 1 >= tokens.length || tokens[closingIndex + 1] !== ':') {
          return `Nach 'if'-Bedingung muss ':' folgen`;
        }
      }
      
      if (tokens[i] === 'else') {
        // else muss von ':' gefolgt werden
        if (i + 1 >= tokens.length || tokens[i + 1] !== ':') {
          return `'else' muss von ':' gefolgt werden`;
        }
      }
    }
    
    return true;
  }
  
  validateFunctionParams(functionName, params) {
    // Entferne Kommas für die Validierung
    const actualParams = params.filter(p => p !== ',');
    
    switch (functionName) {
      case 'isSet':
      case 'isItemSet':
        // Diese Funktionen erwarten genau einen Parameter (Item-Referenz)
        if (actualParams.length !== 1) {
          return false;
        }
        return this.isValidItemReference(actualParams[0]);
      
      default:
        return true;
    }
  }
  
  isValidToken(token) {
    // Prüfe, ob Token gültig ist
    const patterns = [
      /^F\.\d+-IG\.\d+-I\.\d+$/, // Item-Referenz
      /^"[^"]*"$/, // String
      /^\d+(\.\d+)?$/, // Nummer
      /^[a-zA-Z_][a-zA-Z0-9_]*$/, // Identifier
      /^[+\-*/%><!():?,:;]$/, // Einzelzeichen-Operatoren
      /^(==|!=|>=|<=|\*\*|and|or|not|if|else|isSet|isItemSet)$/ // Mehrzeichenoperatoren
    ];
    
    return patterns.some(pattern => pattern.test(token));
  }
  
  isValidItemReference(token) {
    return /^F\.\d+-IG\.\d+-I\.\d+$/.test(token);
  }
  
  findMatchingParen(tokens, startIndex) {
    let depth = 0;
    for (let i = startIndex; i < tokens.length; i++) {
      if (tokens[i] === '(') depth++;
      if (tokens[i] === ')') {
        depth--;
        if (depth === 0) return i;
      }
    }
    return -1;
  }
}

// Exportiere eine Singleton-Instanz
export const expressionValidator = new ExpressionValidator(); 