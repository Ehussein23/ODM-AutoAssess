/**
 * ODM-AutoAssess - Vue.js Hauptanwendung
 */

// Neue Vue-Instanz erstellen
new Vue({
  // Element, an das die Vue-Instanz angehängt wird
  el: '#app',
  
  // Vuetify-Konfiguration
  vuetify: new Vuetify({
    theme: {
      dark: false // Standard: Light-Mode aktiviert
    }
  }),
  
  // Anwendungsdaten
  data: {
    // UI-Steuerung
    darkMode: false, // Geändert auf false für Light-Mode
    currentPage: 'home',
    showMetadataDialog: false,
    metadata_html: initialMetadataHtml || '',
    testCases_html: initialTestCasesHtml || '',
    
    // Datei-Upload
    selectedFile: null,
    fileName: '',
    isUploading: false,
    uploadProgress: 0,
    uploadSuccess: false,
    uploadError: '',

    // XML und SVG bezogene Daten
    xmlLoaded: false,
    isDragging: false,
    xmlContent: null,
    
    // SVG-Funktionalität
    metadataViewMode: 'data',
    loadingSvg: false,
    svgLoaded: false,
    svgError: null,
    
    // Dialog-Steuerelemente
    dialogFullscreen: false,
    dialogResizable: false,
    dialogHeight: '80vh',
    dialogWidth: '1200px',
    
    // Für die Execution Logs-Seite
    logContent: null,
    logsLoading: false,
    logsError: null,
    
    // ODM-Informationen
    odmInfo: initialODMInfo || {
      description: '',
      fileOID: '',
      creationDateTime: '',
      odmVersion: '',
      metaDataVersionOID: '',
      studyName: '',
      protocolName: ''
    },

    // Statistik-Zähler
    stats: initialStats || {
      forms: null,
      itemGroups: null,
      items: null,
      languages: null,
      codeLists: null,
      codeListItems: null,
      conditions: null,
      methods: null
    },

    // Neue Eigenschaften für Testfälle
    numTestCases: 1,
    generatingTestCases: false,
    testCasesError: '',
  },
  
  /**
   * Computed Properties
   */
  computed: {
    sidebarClass() {
      return this.darkMode ? 'app-sidebar' : 'app-sidebar';
    },
    contentClass() {
      return this.darkMode ? 'app-content' : 'app-content';
    },
    headerClass() {
      return this.darkMode ? 'app-header' : 'app-header';
    },
    themeButtonClass() {
      return this.darkMode ? 'theme-toggle-btn' : 'theme-toggle-btn';
    }
  },
  
  /**
   * Wird ausgeführt, wenn die Vue-Instanz eingehängt wurde
   */
  mounted() {
    // Simuliere Ladezustand für die Tabelle
    this.tableLoading = true;
    setTimeout(() => {
      this.tableLoading = false;
      // Hier könnten API-Anfragen für echte Daten stehen
      
    }, 1500);
    
    // Event-Listener für Drag-and-Drop
    this.initDragAndDrop();
    
    // Prüfen auf gespeicherte Theme-Einstellung im localStorage
    const savedTheme = localStorage.getItem('darkMode');
    if (savedTheme !== null) {
      this.darkMode = savedTheme === 'true';
      this.applyTheme();
    }
    
    // Falls der View-Modus bereits auf 'ermodel' steht, SVG laden
    if (this.metadataViewMode === 'ermodel') {
      this.$nextTick(() => {
        this.loadSvg();
      });
    }
    
    // Event-Listener für Dialog-Öffnung
    this.$watch('showMetadataDialog', (newVal) => {
      if (newVal && this.dialogResizable) {
        this.$nextTick(() => {
          this.initResizable();
        });
      }
      
      // SVG neu laden, wenn der Dialog geöffnet wird und wir im ER-Model-Modus sind
      if (newVal && this.metadataViewMode === 'ermodel') {
        this.$nextTick(() => {
          this.loadSvg();
        });
      }
    });
    
    // Laden der Test Cases
    if (initialTestCasesHtml) {
      this.testCases_html = initialTestCasesHtml;
    } else {
      this.refreshTestCases();
    }
    
    // Füge globalen Event-Listener für das Schließen des Dialogs hinzu
    document.addEventListener('close-dialog', () => {
      console.log('Dialog schließen Event empfangen');
      this.showMetadataDialog = false;
    });
    
    // Watch für Seitenwechsel
    this.$watch('currentPage', (newPage) => {
      if (newPage === 'execution-logs') {
        this.refreshLogs();
      }
    });
  },
  
  // Methoden
  methods: {
    /**
     * Theme auf das HTML-Element anwenden
     */
    applyTheme() {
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
    },
    
    /**
     * Umschalten zwischen Dark- und Light-Mode
     */
    toggleTheme() {
      this.darkMode = !this.darkMode;
      this.applyTheme();
    },
    
    /**
     * Initialisierung für Drag-and-Drop-Funktionalität
     */
    initDragAndDrop() {
      const dropArea = document.querySelector('.file-upload-area');
      if (!dropArea) return;
      
      // Ereignishandler: Standardverhalten verhindern
      const preventDefaults = (e) => {
        e.preventDefault();
        e.stopPropagation();
      };
      
      // Event-Listener für Drag-Events
      ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, preventDefaults, false);
      });
      
      // Visuelle Hinweise beim Draggen hinzufügen
      ['dragenter', 'dragover'].forEach(eventName => {
        dropArea.addEventListener(eventName, () => {
          dropArea.classList.add('highlight');
        });
      });
      
      // Visuelle Hinweise beim Verlassen/Loslassen entfernen
      ['dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, () => {
          dropArea.classList.remove('highlight');
        });
      });
      
      // Event-Handler für Drop-Ereignis
      dropArea.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        
        if (files.length > 0) {
          this.handleFileSelection(files[0]);
        }
      });
    },
    
    /**
     * Datei über den Browse-Button auswählen
     * Jetzt wird der versteckte Input verwendet
     */
    browseFiles() {
      this.$refs.fileInput.click();
    },
    
    /**
     * Event-Handler für die Änderung des versteckten Datei-Inputs
     */
    onFileChange(event) {
      if (event.target.files.length > 0) {
        this.handleFileSelection(event.target.files[0]);
      }
    },
    
    /**
     * Behandelt die Auswahl einer Datei (von Drag & Drop oder Browse)
     */
    handleFileSelection(file) {
      // Prüfen, ob es sich um eine XML-Datei handelt
      if (file.type !== 'text/xml' && !file.name.toLowerCase().endsWith('.xml')) {
        this.uploadError = 'Bitte nur XML-Dateien hochladen';
        setTimeout(() => {
          this.uploadError = '';
        }, 3000);
        return;
      }
      
      // Datei für späteren Upload speichern
      this.selectedFile = file;
      this.fileName = file.name;
      
      // Upload-Status zurücksetzen
      this.uploadSuccess = false;
      this.uploadError = '';
      this.uploadProgress = 0;
    },
    
    /**
     * Ausgewählte Datei entfernen
     */
    removeSelectedFile() {
      this.selectedFile = null;
      this.fileName = '';
      this.uploadSuccess = false;
      this.uploadError = '';
      this.uploadProgress = 0;
    },
    
    /**
     * Gewählte Datei zum Server hochladen
     */
    uploadFile() {
      if (!this.selectedFile) {
        this.uploadError = 'Bitte zuerst eine Datei auswählen';
        setTimeout(() => { this.uploadError = ''; }, 3000);
        return;
      }
    
      const formData = new FormData();
      formData.append('xml_file', this.selectedFile);
      // Falls du die Anzahl der Testfälle dynamisch hast:
      formData.append('num_test_cases', 0); // Beispielwert, ersetze durch deinen Wert
    
      this.isUploading = true;
      this.uploadProgress = 0;
      this.uploadSuccess = false;
      this.uploadError = '';
    
      axios.post('/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.lengthComputable) {
            this.uploadProgress = Math.round((progressEvent.loaded / progressEvent.total) * 100);
          }
        }
      })
      .then(response => {
        if (response.data.status === 'success') {
          // Daten vom Server aktualisieren
          this.odmInfo = response.data.odm_info || this.odmInfo;
          this.stats = response.data.stats || this.stats;
          this.metadata_html = response.data.metadata_html || this.metadata_html;
          this.testCases_html = ""; // Testfälle zurücksetzen
          
          // Erfolgsmeldung anzeigen
          this.uploadSuccess = true;
          
          // Datei-Auswahl zurücksetzen
          setTimeout(() => {
            this.selectedFile = null;
            this.fileName = '';
            this.uploadSuccess = false;
          }, 3000);
          
          // Visuelles Feedback
          this.$vuetify.theme.dark = this.darkMode;  // Theme aktualisieren
        } else {
          // Bei unerwarteter Antwort trotz Status 200
          this.uploadError = response.data.message || 'Unerwarteter Fehler beim Upload';
          setTimeout(() => { this.uploadError = ''; }, 3000);
        }
      })
      .catch(error => {
        console.error('Upload-Fehler:', error);
        if (error.response && error.response.data && error.response.data.message) {
          this.uploadError = error.response.data.message;
        } else {
          this.uploadError = 'Fehler beim Hochladen der Datei: ' + (error.message || 'Netzwerkfehler');
        }
        setTimeout(() => { this.uploadError = ''; }, 5000);
      })
      .finally(() => {
        this.isUploading = false;
        this.uploadProgress = 100; // Upload abgeschlossen
      });
    },
    
    /**
     * Upload-Vorgang abbrechen
     */
    cancelUpload() {
      this.removeSelectedFile();
    },
    
    /**
     * SVG laden und anzeigen
     */
    loadSvg() {
      if (this.metadataViewMode !== 'ermodel') return;
      
      this.loadingSvg = true;
      this.svgLoaded = false;
      this.svgError = null;
      
      const svgContainer = document.getElementById('svg-container');
      if (!svgContainer) {
        this.svgError = "SVG-Container nicht gefunden";
        this.loadingSvg = false;
        return;
      }
      
      fetch('/get_svg')
        .then(response => {
          if (!response.ok) {
            throw new Error(`Fehler beim Laden des SVG: ${response.status}`);
          }
          return response.text();
        })
        .then(svgContent => {
          svgContainer.innerHTML = svgContent;
          
          setTimeout(() => {
            const svgElement = svgContainer.querySelector('svg');
            if (svgElement) {
              // Verwende den erweiterten SVG-Handler, falls verfügbar
              if (window.svgHandlers && typeof window.svgHandlers.initialize === 'function') {
                window.svgHandlers.initialize(svgElement, {
                  fit: true,
                  center: true
                });
              } else {
                // Fallback zur alten Methode
                this.initializeSvgPanZoom(svgElement);
              }
              this.svgLoaded = true;
            } else {
              this.svgError = "SVG-Element nicht gefunden";
            }
            this.loadingSvg = false;
          }, 100);
        })
        .catch(error => {
          this.svgError = error.message;
          this.loadingSvg = false;
          svgContainer.innerHTML = `
            <div class="text-center py-4">
              <v-icon large color="error">mdi-alert-circle</v-icon>
              <div class="mt-2">Fehler beim Laden: ${error.message}</div>
            </div>
          `;
        });
    },
    
    /**
     * SVG-Pan-Zoom initialisieren
     */
    initializeSvgPanZoom(svgElement) {
      try {
        const panZoomInstance = svgPanZoom(svgElement, {
          zoomEnabled: true,
          controlIconsEnabled: true,
          fit: true,
          center: true,
          minZoom: 0.1,
          maxZoom: 10,
          zoomScaleSensitivity: 0.5
        });

        // Falls Fenstergröße sich ändert, SVG anpassen
        window.addEventListener("resize", () => {
          panZoomInstance.resize();
          panZoomInstance.fit();
          panZoomInstance.center();
        });
        
        return panZoomInstance;
      } catch (error) {
        console.error("Fehler beim Initialisieren von svgPanZoom:", error);
        this.svgError = "Fehler beim Initialisieren der Zoom-Funktionalität";
        return null;
      }
    },
    
    /**
     * SVG-Datei herunterladen
     */
    downloadSvg() {
      window.location.href = '/download_svg';
    },
    
    /**
     * SVG als PNG exportieren
     */
    downloadPng() {
      const svgElement = document.querySelector('#svg-container svg');
      if (!svgElement) {
        this.svgError = "Kein SVG zum Exportieren vorhanden";
        return;
      }
      
      const svgRect = svgElement.getBoundingClientRect();
      const canvas = document.createElement('canvas');
      canvas.width = svgRect.width;
      canvas.height = svgRect.height;
      const ctx = canvas.getContext('2d');
      
      const img = new Image();
      img.onload = function() {
        ctx.drawImage(img, 0, 0);
        
        const downloadLink = document.createElement('a');
        downloadLink.href = canvas.toDataURL('image/png');
        downloadLink.download = 'diagram.png';
        document.body.appendChild(downloadLink);
        downloadLink.click();
        document.body.removeChild(downloadLink);
      };
      
      const svgData = new XMLSerializer().serializeToString(svgElement);
      const svgBlob = new Blob([svgData], {type: 'image/svg+xml;charset=utf-8'});
      const url = URL.createObjectURL(svgBlob);
      
      img.src = url;
    },
    
    /**
     * Dialog auf Vollbild umschalten
     */
    toggleDialogFullscreen() {
      this.dialogFullscreen = !this.dialogFullscreen;
      this.$nextTick(() => {
        // SVG neu laden, wenn wir im ER-Model-Modus sind
        if (this.metadataViewMode === 'ermodel') {
          this.loadSvg();
        }
      });
    },
    
    /**
     * Resizable-Modus umschalten
     */
    toggleDialogResize() {
      this.dialogResizable = !this.dialogResizable;
      
      if (this.dialogResizable && !this.dialogFullscreen) {
        this.$nextTick(() => {
          this.initResizable();
        });
      }
    },
    
    /**
     * Resizable-Funktion initialisieren
     */
    initResizable() {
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
    },
    
    /**
     * Berechnete Styles für den SVG-Container
     */
    getSvgContainerStyle() {
      if (this.dialogFullscreen) {
        return {
          width: '100%',
          height: 'calc(100vh - 180px)',
          minHeight: '500px'
        };
      } else {
        return {
          width: '100%',
          height: '500px',
          minHeight: '500px'
        };
      }
    },
    
    /**
     * Test Cases aktualisieren
     */
    refreshTestCases() {
      axios.get('/get_test_cases')
        .then(response => {
          if (response.data.status === 'success') {
            this.testCases_html = response.data.testCases_html;
          } else {
            console.error('Fehler beim Laden der Test Cases:', response.data.message);
          }
        })
        .catch(error => {
          console.error('Fehler beim Laden der Test Cases:', error);
        });
    },
    
    /**
     * Logs vom Server laden
     */
    refreshLogs() {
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
    },
    
    /**
     * Logs als Textdatei herunterladen
     */
    downloadLogs() {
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
    },
    
    /**
     * Testfälle generieren
     */
    generateTestCases() {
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
          this.testCases_html = response.data.testCases_html;
          // Erfolgsmeldung anzeigen
          this.$vuetify.snackbar.text = response.data.message;
          this.$vuetify.snackbar.color = 'success';
          this.$vuetify.snackbar.timeout = 3000;
          this.$vuetify.snackbar.show = true;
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
    },
  },
  
  // Watch für Änderungen am View-Modus
  watch: {
    metadataViewMode(newVal) {
      if (newVal === 'ermodel') {
        this.$nextTick(() => {
          this.loadSvg();
        });
      }
    }
  }
});