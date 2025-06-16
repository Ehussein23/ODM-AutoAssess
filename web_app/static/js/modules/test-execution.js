/**
 * Test-Execution Modul für ODM-AutoAssess
 */

export function runSeleniumTests() {
  this.testRunning = true;
  this.testButtonDisabled = true;
  this.allureButtonDisabled = true;
  
  // Benachrichtigung anzeigen
  this.showSnackbar("Tests werden ausgeführt. Dies kann einige Zeit dauern...");
  
  axios.post("/run_selenium_tests", {})
    .then(response => {
      if (response.data.status && response.data.task_id) {
        const taskId = response.data.task_id;
        
        // Status regelmäßig prüfen
        this.statusCheckInterval = setInterval(() => {
          this.checkTestStatus(taskId);
        }, 5000);
      } else {
        this.showSnackbar("Fehler: " + (response.data.error || "Unbekannter Fehler"));
        this.testButtonDisabled = false;
        this.testRunning = false;
      }
    })
    .catch(error => {
      console.error("Fehler beim Ausführen der Tests:", error);
      this.showSnackbar("Fehler beim Ausführen der Tests");
      this.testButtonDisabled = false;
      this.testRunning = false;
    });
}

export function checkTestStatus(taskId) {
  // Timeout-Zähler hinzufügen
  if (!this.checkCounter) this.checkCounter = 0;
  this.checkCounter++;
  
  // Nach 30 Versuchen (ca. 2,5 Minuten) automatisch abbrechen
  if (this.checkCounter > 30) {
    clearInterval(this.statusCheckInterval);
    this.showSnackbar("Test-Timeout: Der Vorgang wurde nach 2,5 Minuten automatisch beendet", "error");
    this.testButtonDisabled = false;
    this.testRunning = false;
    this.checkCounter = 0;
    return;
  }
  
  axios.get(`/test_status/${taskId}`)
    .then(response => {
      console.log("Test Status:", response.data); // Log für Debugging
      
      if (response.data.status === "completed") {
        clearInterval(this.statusCheckInterval);
        this.showSnackbar("Tests erfolgreich abgeschlossen!");
        this.allureButtonDisabled = false;
        this.testButtonDisabled = false;
        this.testRunning = false;
        this.checkCounter = 0;
      } else if (response.data.status === "failed") {
        clearInterval(this.statusCheckInterval);
        this.showSnackbar("Tests fehlgeschlagen!");
        this.testButtonDisabled = false;
        this.testRunning = false;
        this.checkCounter = 0;
      } else {
        // Zeige den Status an
        if (this.checkCounter % 5 === 0) { // Nur alle 5 Checks anzeigen
          this.showSnackbar(`Test läuft: ${response.data.state || 'pending'}`);
        }
      }
    })
    .catch(error => {
      console.error("Fehler beim Abrufen des Test-Status:", error);
      clearInterval(this.statusCheckInterval);
      this.showSnackbar("Fehler beim Abrufen des Test-Status");
      this.testButtonDisabled = false;
      this.testRunning = false;
      this.checkCounter = 0;
    });
}

export function runAllureServer() {
  this.generatingReport = true;
  this.showSnackbar("Generiere Testberichte, bitte warten...");
  
  axios.post("/run_allure_server", {})
    .then(response => {
      if (response.data.url) {
        console.log("Öffne Allure-Bericht unter:", response.data.url);
        window.open(response.data.url, "_blank");
        this.showSnackbar("Testberichte sind fertig! Wird in einem neuen Fenster geöffnet.");
      } else {
        this.showSnackbar("Fehler beim Generieren des Allure-Berichts: " + response.data.error);
      }
      this.generatingReport = false;
    })
    .catch(error => {
      console.error("Fehler:", error);
      this.showSnackbar("Fehler beim Generieren des Allure-Berichts");
      this.generatingReport = false;
    });
}

export function cancelTests() {
  if (this.statusCheckInterval) {
    clearInterval(this.statusCheckInterval);
    this.statusCheckInterval = null;
  }
  
  this.showSnackbar("Tests wurden manuell abgebrochen");
  this.testButtonDisabled = false;
  this.testRunning = false;
  this.checkCounter = 0;
  
  // Optional: Backend über Abbruch informieren
  // axios.post("/cancel_test", { /* Daten */ });
} 