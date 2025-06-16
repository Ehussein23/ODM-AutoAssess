/**
 * ODM-AutoAssess - UI-Hilfsfunktionen
 * Enthält Theme-Verwaltung, Dialog-Steuerung und allgemeine UI-Funktionen
 */

/**
 * Theme auf das HTML-Element anwenden
 */
export function applyTheme() {
  // Vuetify Theme aktualisieren
  this.$vuetify.theme.dark = this.darkMode;
  
  // CSS-Variablen über data-theme-Attribut aktualisieren
  if (this.darkMode) {
    document.documentElement.setAttribute('data-theme', 'dark');
  } else {
    document.documentElement.removeAttribute('data-theme');
  }
  
  // Theme in localStorage speichern
  localStorage.setItem('darkMode', this.darkMode);
}

/**
 * Umschalten zwischen Dark- und Light-Mode
 */
export function toggleTheme() {
  this.darkMode = !this.darkMode;
  this.applyTheme();
}

/**
 * Dialog auf Vollbild umschalten
 */
export function toggleDialogFullscreen() {
  this.dialogFullscreen = !this.dialogFullscreen;
  this.$nextTick(() => {
    // SVG neu laden, wenn wir im ER-Model-Modus sind
    if (this.metadataViewMode === 'ermodel') {
      this.loadSvg();
    }
  });
}

/**
 * Resizable-Modus umschalten
 */
export function toggleDialogResize() {
  this.dialogResizable = !this.dialogResizable;
  
  if (this.dialogResizable && !this.dialogFullscreen) {
    this.$nextTick(() => {
      this.initResizable();
    });
  }
}

/**
 * Resizable-Funktion initialisieren
 */
export function initResizable() {
  const dialog = document.querySelector('.resizable-dialog');
  const handle = document.querySelector('.resize-handle-se');
  
  if (!dialog || !handle) return;
  
  let isResizing = false;
  let startX, startY, startWidth, startHeight;
  
  const startResize = (e) => {
    isResizing = true;
    startX = e.clientX;
    startY = e.clientY;
    startWidth = parseInt(document.defaultView.getComputedStyle(dialog).width, 10);
    startHeight = parseInt(document.defaultView.getComputedStyle(dialog).height, 10);
    
    document.addEventListener('mousemove', doResize);
    document.addEventListener('mouseup', stopResize);
    e.preventDefault();
  };
  
  const doResize = (e) => {
    if (!isResizing) return;
    
    const width = startWidth + e.clientX - startX;
    const height = startHeight + e.clientY - startY;
    
    if (width > 400) {
      dialog.style.width = `${width}px`;
    }
    
    if (height > 300) {
      dialog.style.height = `${height}px`;
    }
    
    // SVG aktualisieren, wenn wir im ER-Model-Modus sind
    if (this.metadataViewMode === 'ermodel') {
      const svgContainer = document.getElementById('svg-container');
      if (svgContainer) {
        svgContainer.style.height = `${height - 200}px`;
        
        // Pan-Zoom-Instanz aktualisieren, falls vorhanden
        if (window.svgHandlers && typeof window.svgHandlers.resize === 'function') {
          window.svgHandlers.resize();
        } else {
          const svgElement = svgContainer.querySelector('svg');
          if (svgElement && window.svgPanZoom && window.svgPanZoom(svgElement)) {
            window.svgPanZoom(svgElement).resize();
            window.svgPanZoom(svgElement).fit();
            window.svgPanZoom(svgElement).center();
          }
        }
      }
    }
  };
  
  const stopResize = () => {
    isResizing = false;
    document.removeEventListener('mousemove', doResize);
    document.removeEventListener('mouseup', stopResize);
  };
  
  handle.addEventListener('mousedown', startResize);
}

/**
 * Hilfsmethode für Snackbar-Nachrichten
 */
export function showSnackbar(message, type = 'info') {
  this.snackbar = {
    show: true,
    message: message,
    color: type === 'success' ? 'success' : type === 'error' ? 'error' : 'info',
    timeout: 3000 // Automatisch nach 3 Sekunden schließen
  };
}

/**
 * Anwendung beenden und Daten löschen
 */
export function terminateAndCleanup() {
  // Bestätigungsdialog anzeigen
  if (!confirm('Möchten Sie die Anwendung wirklich beenden und alle Daten löschen? Diese Aktion kann nicht rückgängig gemacht werden.')) {
    return; // Abbrechen, wenn der Benutzer nicht bestätigt
  }
  
  // API-Aufruf zum Beenden und Löschen
  axios.post('/terminate_and_cleanup')
    .then(response => {
      if (response.data.status === 'success') {
        // Erfolgreich - zur Abschiedsseite navigieren
        window.location.href = '/goodbye';
      } else {
        // Fehler - zeige Fehlermeldung
        alert('Fehler beim Beenden der Anwendung: ' + (response.data.message || 'Unbekannter Fehler'));
      }
    })
    .catch(error => {
      console.error('Fehler beim Beenden der Anwendung:', error);
      alert('Fehler beim Beenden der Anwendung: ' + (error.response?.data?.message || error.message || 'Unbekannter Fehler'));
    });
}

/**
 * Anwendung zurücksetzen
 */
export function resetApplication() {
  console.log("App wird zurückgesetzt...");
  // Alle relevanten Daten zurücksetzen
  this.testCases_data = null;
  this.selectedDetailItem = null;
  this.showDetailDialog = false;
  this.answerChangeStatus = null;
  
  // Testfälle neu laden
  this.refreshTestCases();
  
  // Erfolgsmeldung
  this.$vuetify.snackbar = {
    text: 'Anwendung wurde zurückgesetzt',
    color: 'info',
    timeout: 3000,
    show: true
  };
}
