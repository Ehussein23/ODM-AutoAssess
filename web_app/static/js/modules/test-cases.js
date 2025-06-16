/**
 * ODM-AutoAssess - Testfall-Funktionalität
 * Verwaltung, Generierung und Aktualisierung von Testfällen
 */

/**
 * Antwort ändern
 */
export function changeAnswer(item, newAnswer, customText = null) {
  // Wenn bereits ein Update läuft, nichts tun
  if (this.updatingAnswer) return;

  console.log("Ändere Antwort für:", item);
  
  this.updatingAnswer = true;
  this.answerChangeStatus = null;
  
  // WICHTIG: Verwende die test_case_id vom Item
  const testCaseId = item.test_case_id; 
  
  // Erstelle die Daten für den API-Aufruf
  // Für Texteingaben verwenden wir customText Parameter
  const updateData = {
    testCaseId: testCaseId,
    itemOID: item.ItemOID,
    newAnswerCodedValue: customText !== null ? customText : newAnswer.coded_value,
    newAnswerText: customText !== null ? customText : newAnswer.decode
  };
  
  console.log("Sende API-Anfrage mit:", updateData);
  
  // API-Aufruf zum Aktualisieren der Antwort
  axios.post('/update_test_case_answer', updateData)
    .then(response => {
      console.log("API-Antwort:", response.data);
      
      if (response.data.status === 'success') {
        // WICHTIG: Direkte Aktualisierung des selectedDetailItem für sofortige Anzeige im Dialog
        if (this.selectedDetailItem && this.selectedDetailItem.ItemOID === item.ItemOID) {
          // Aktualisiere die Antworten im aktuell geöffneten Dialog
          this.selectedDetailItem.Answers = updateData.newAnswerText;
          this.selectedDetailItem['Answers-Text'] = updateData.newAnswerText;
          this.selectedDetailItem.CodedValue = updateData.newAnswerCodedValue;
          
          // Aktualisiere den selected-Status für alle verfügbaren Antworten (falls vorhanden)
          if (this.selectedDetailItem.available_answers && !customText) {
            this.selectedDetailItem.available_answers.forEach(answer => {
              answer.selected = (answer.coded_value === newAnswer.coded_value);
            });
          }
        }

        // Statt lokaler Aktualisierung immer komplett neu laden
        this.refreshTestCases();
        
        this.answerChangeStatus = { 
          type: 'success', 
          message: 'Antwort erfolgreich aktualisiert! Scores und Bedingungen wurden neu berechnet.' 
        };
        
        // Nach kurzer Zeit Status zurücksetzen
        setTimeout(() => {
          this.answerChangeStatus = null;
        }, 3000);
      } else {
        console.error("API-Fehler:", response.data.message);
        this.answerChangeStatus = { 
          type: 'error', 
          message: response.data.message || 'Fehler beim Aktualisieren der Antwort' 
        };
      }
    })
    .catch(error => {
      console.error("API-Fehler:", error);
      
      this.answerChangeStatus = { 
        type: 'error', 
        message: 'Fehler bei der Verarbeitung: ' + (error.message || 'Unbekannter Fehler') 
      };
    })
    .finally(() => {
      this.updatingAnswer = false;
    });
}

/**
 * Findet den Index des Testfalls, der das gegebene Item enthält
 */
export function findTestCaseIndex(itemOID) {
  console.log("Suche nach ItemOID:", itemOID);
  
  for (let i = 0; i < this.testCases_data.length; i++) {
    const testCase = this.testCases_data[i];
    console.log(`Prüfe Testfall ${i+1} (ID: ${testCase.test_case_id})`);
    
    const itemsWithOID = testCase.items.filter(item => item.ItemOID === itemOID);
    console.log(`  Gefundene Items mit dieser OID: ${itemsWithOID.length}`);
    
    if (itemsWithOID.length > 0) {
      console.log(`  Testfall ${i+1} enthält das gesuchte Item!`);
      return i;
    }
  }
  
  console.log("Kein Testfall mit diesem Item gefunden!");
  return -1;
}

/**
 * Aktualisiert die lokalen Daten nach einer erfolgreichen Antwortänderung
 */
export function updateLocalAnswer(testCaseIndex, itemOID, newAnswer) {
  console.log("Aktualisiere lokale Daten für Testfall-Index:", testCaseIndex);
  console.log("ItemOID:", itemOID);
  console.log("Neue Antwort:", JSON.stringify(newAnswer));
  
  if (!this.testCases_data[testCaseIndex]) {
    console.error("FEHLER: Testfall nicht gefunden für Index:", testCaseIndex);
    return;
  }
  
  const testCase = this.testCases_data[testCaseIndex];
  const itemIndex = testCase.items.findIndex(item => item.ItemOID === itemOID);
  
  console.log("Item-Index im Testfall:", itemIndex);
  
  if (itemIndex === -1) {
    console.error("FEHLER: Item nicht gefunden im Testfall:", testCaseIndex);
    return;
  }
  
  const item = testCase.items[itemIndex];
  
  console.log("Vorher - Item:", JSON.stringify(item));
  
  // Objekt-Referenzen komplett ersetzen um Reaktivitätsprobleme zu umgehen
  const updatedItem = {...item};
  
  // Alle Antworten deselektieren und neu setzen
  if (updatedItem.available_answers) {
    updatedItem.available_answers = updatedItem.available_answers.map(answer => ({
      ...answer,
      selected: answer.coded_value === newAnswer.coded_value
    }));
  }
  
  // Item-Daten aktualisieren
  updatedItem['Answers-Text'] = newAnswer.decode;
  updatedItem.CodedValue = newAnswer.coded_value;
  
  // Gesamtes Array-Element ersetzen für maximale Reaktivität
  this.$set(testCase.items, itemIndex, updatedItem);
  
  console.log("Nachher - Aktualisiertes Item:", JSON.stringify(updatedItem));
  
  // Dialog-Item aktualisieren, wenn es das aktuelle ist
  if (this.selectedDetailItem && this.selectedDetailItem.ItemOID === itemOID) {
    this.selectedDetailItem = {...updatedItem};
  }
  
  console.log("Lokale Aktualisierung abgeschlossen");
}

/**
 * Vorverarbeitung der Testfalldaten für UI-Interaktion
 */
export function preprocessTestCaseData(testCases) {
  if (!testCases) return [];
  
  console.log("Verarbeite Testfalldaten:", testCases);
  
  return testCases.map(testCase => {
    console.log(`Verarbeite Testfall ${testCase.test_case_id}`);
    
    // Jedem Item die Testfall-ID zuweisen
    const enhancedItems = testCase.items.map(item => {
      console.log(`Item ${item.ItemOID} bekommt test_case_id = ${testCase.test_case_id}`);
      return {
        ...item,
        test_case_id: testCase.test_case_id // Explizite Verknüpfung hinzufügen
      };
    });
    
    return {
      ...testCase,
      items: enhancedItems
    };
  });
}

/**
 * Test Cases aktualisieren - Aktualisiert für JSON
 */
export function refreshTestCases() {
  console.log("Lade Testfälle vom Server...");
  
  axios.get('/get_test_cases')
    .then(response => {
      if (response.data.status === 'success') {
        // Verarbeite JSON-Daten anstatt HTML
        const newTestCases = this.preprocessTestCaseData(response.data.testCases_data);
        
        // Vollständige Neuzuweisung für maximale Reaktivität
        this.testCases_data = newTestCases;
        
        // Falls ein Dialog geöffnet ist, aktualisiere dessen Inhalt
        if (this.showDetailDialog && this.selectedDetailItem) {
          // Suche das entsprechende Item in den aktualisierten Daten
          const updatedItem = this.findItemById(
            this.selectedDetailItem.ItemOID, 
            this.selectedDetailItem.test_case_id
          );
          
          if (updatedItem) {
            // Aktualisiere den Dialog mit den neuen Daten
            this.selectedDetailItem = JSON.parse(JSON.stringify(updatedItem));
          }
        }
      } else {
        console.error('Fehler beim Laden der Test Cases:', response.data.message);
      }
    })
    .catch(error => {
      console.error('Fehler beim Laden der Test Cases:', error);
    });
}

/**
 * Neue Hilfsmethode zum Finden eines Items anhand von ItemOID und test_case_id
 */
export function findItemById(itemOID, testCaseId) {
  if (!this.testCases_data) return null;
  
  // Finde den Testfall
  const testCase = this.testCases_data.find(tc => tc.test_case_id === testCaseId);
  if (!testCase || !testCase.items) return null;
  
  // Finde das Item
  return testCase.items.find(item => item.ItemOID === itemOID);
}

/**
 * Testfälle generieren - Aktualisiert für JSON
 */
export function generateTestCases() {
  if (this.generatingTestCases) return;
  
  this.generatingTestCases = true;
  this.testCasesError = '';
  
  // Debugging-Ausgabe
  console.log("Generiere Testfälle mit Anzahl:", this.numTestCases);
  
  axios.post('/generate_test_cases', {
    num_test_cases: this.numTestCases
  })
  .then(response => {
    console.log("Antwort vom Server:", response.data);
    if (response.data.status === 'success') {
      // Vollständige Testfalldaten ausgeben
      console.log("VOLLSTÄNDIGE TESTFALL-DATEN:");
      console.log(JSON.stringify(response.data.testCases_data, null, 2));
      
      // Verarbeite JSON-Daten anstatt HTML
      this.testCases_data = this.preprocessTestCaseData(response.data.testCases_data);
      
      // Erfolgsmeldung anzeigen
      this.showSnackbar(response.data.message, 'success');
    } else {
      this.testCasesError = response.data.message;
    }
  })
  .catch(error => {
    console.error('Fehler beim Generieren der Testfälle:', error);
    if (error.response && error.response.data && error.response.data.message) {
      this.testCasesError = error.response.data.message;
    } else {
      this.testCasesError = 'Fehler beim Generieren der Testfälle: ' + (error.message || 'Unbekannter Fehler');
    }
  })
  .finally(() => {
    this.generatingTestCases = false;
  });
}

/**
 * Grundlegende Hilfsfunktion zum tiefgreifenden Aktualisieren verschachtelter Objekte
 */
export function forceReactivityUpdate() {
  // Der Trick ist, eine komplett neue Referenz zu erzeugen
  this.testCases_data = JSON.parse(JSON.stringify(this.testCases_data));
}

/**
 * Explizite Funktion zum Neu-Laden der Testfälle
 */
export function forceReloadTestCases() {
  this.refreshTestCases();
  this.showSnackbar('Testfälle wurden neu geladen und Scores aktualisiert', 'info');
}

/**
 * Texteingabe speichern und changeAnswer-Methode aufrufen
 */
export function saveTextAnswer() {
  if (!this.selectedDetailItem) return;
  
  // Leere Eingabe verhindern
  if (!this.textInputValue.trim()) {
    this.answerChangeStatus = {
      type: 'error',
      message: 'Bitte geben Sie einen Wert ein'
    };
    return;
  }
  
  // Rufe changeAnswer mit dem eingegebenen Text auf
  this.changeAnswer(this.selectedDetailItem, null, this.textInputValue);
}
