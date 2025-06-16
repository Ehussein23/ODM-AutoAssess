/**
 * ODM-AutoAssess - JSON-Verwaltung
 * Funktionen für die Anzeige und den Export von JSON-Daten
 */

/**
 * Lädt alle JSON-Metadaten vom Server
 */
export function loadJsonMetadata() {
  this.loadingJsonMetadata = true;
  
  // Lade jede Datei einzeln
  const fileTypes = [
    'odm_info', 
    'study_events', 
    'forms', 
    'item_group_defs', 
    'item_defs', 
    'code_lists', 
    'condition_defs', 
    'method_defs', 
    'measurement_units'
  ];
  
  // Erstelle ein Array von Promises für alle Anfragen
  const promises = fileTypes.map(fileType => {
    return axios.get(`/get_json_metadata?type=${fileType}`)
      .then(response => {
        // Bestimme den richtigen Speicherort basierend auf fileType
        let targetProperty;
        switch(fileType) {
          case 'odm_info':
            targetProperty = 'odmInfo';
            break;
          case 'study_events':
            targetProperty = 'studyEvents';
            break;
          case 'forms':
            targetProperty = 'forms';
            break;
          case 'item_group_defs':
            targetProperty = 'itemGroupDefs';
            break;
          case 'item_defs':
            targetProperty = 'itemDefs';
            break;
          case 'code_lists':
            targetProperty = 'codeLists';
            break;
          case 'condition_defs':
            targetProperty = 'conditionDefs';
            break;
          case 'method_defs':
            targetProperty = 'methodDefs';
            break;
          case 'measurement_units':
            targetProperty = 'measurementUnits';
            break;
        }
        
        if (targetProperty) {
          this.jsonMetadata[targetProperty] = response.data;
        }
        
        return response.data;
      })
      .catch(error => {
        console.error(`Fehler beim Laden von ${fileType}:`, error);
        return null;
      });
  });
  
  // Warte auf alle Promises und gib ein Promise zurück
  return Promise.all(promises)
    .then(results => {
      console.log('Alle JSON-Metadaten geladen:', results);
      
      // Lade auch die kompletten Metadaten
      return axios.get('/get_json_metadata?type=metadata_complete')
        .then(response => {
          this.jsonMetadata.complete = response.data;
          console.log('Komplette Metadaten geladen');
          return response.data;
        })
        .catch(error => {
          console.error('Fehler beim Laden der kompletten Metadaten:', error);
          return null;
        });
    })
    .finally(() => {
      this.loadingJsonMetadata = false;
      console.log('JSON-Metadaten-Ladevorgang abgeschlossen');
      console.log('Verfügbare itemDefs:', this.jsonMetadata.itemDefs?.length || 0);
    });
}

/**
 * Lädt JSON-Metadaten für einen bestimmten Typ
 */
export function loadJsonMetadataType(fileType) {
  return axios.get(`/get_json_metadata?type=${fileType}`)
    .then(response => {
      console.log(`${fileType} JSON-Daten geladen:`, response.data);
      return response.data;
    })
    .catch(error => {
      console.error(`Fehler beim Laden von ${fileType}:`, error);
      throw error;
    });
}

/**
 * Exportiert JSON-Daten als Datei
 */
export function downloadJsonFile(fileType) {
  console.log('Downloading JSON file:', fileType);
  
  // Erstelle einen temporären Link zum Download
  const link = document.createElement('a');
  link.href = `/download_json_metadata?type=${fileType}`;
  link.download = `${fileType}.json`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
