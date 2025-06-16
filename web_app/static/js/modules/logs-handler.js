/**
 * ODM-AutoAssess - Log-Verwaltung
 * Funktionen für die Verwaltung und Anzeige von Ausführungs-Logs
 */

/**
 * Logs vom Server laden
 */
export function refreshLogs() {
  this.logsLoading = true;
  this.logsError = null;
  
  axios.get('/get_logs')
    .then(response => {
      if (response.data.log_content) {
        this.logContent = response.data.log_content;
      } else {
        this.logsError = 'No log content received';
      }
    })
    .catch(error => {
      console.error('Fehler beim Laden der Logs:', error);
      if (error.response && error.response.data && error.response.data.error) {
        this.logsError = error.response.data.error;
      } else {
        this.logsError = 'Failed to load logs: ' + (error.message || 'Unknown error');
      }
    })
    .finally(() => {
      this.logsLoading = false;
    });
}

/**
 * Logs als Textdatei herunterladen
 */
export function downloadLogs() {
  if (!this.logContent) return;
  
  // HTML-Tags entfernen, um reinen Text zu erhalten
  const plainText = this.logContent
    .replace(/<pre>/g, '')
    .replace(/<\/pre>/g, '')
    .replace(/<span[^>]*>/g, '')
    .replace(/<\/span>/g, '')
    .replace(/<br>/g, '\n');
  
  // Blob erstellen und Download initiieren
  const blob = new Blob([plainText], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'execution_logs.txt';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
