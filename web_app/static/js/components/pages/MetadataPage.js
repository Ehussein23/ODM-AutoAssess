export default {
  name: 'MetadataPage',
  template: `
    <div>
      <div class="page-title">
        <v-icon large>mdi-database</v-icon>
        Metadata
      </div>
      
      <v-container fluid class="px-4">
        <v-card>
          <v-tabs :value="metadataMainTab" @change="$emit('update:metadata-main-tab', $event)" background-color="primary" dark>
            <v-tab>Tree View</v-tab>
            <v-tab>Data View</v-tab>
            <v-tab>Metadata Redefinition</v-tab>
          </v-tabs>
          
          <v-tabs-items :value="metadataMainTab" @change="$emit('update:metadata-main-tab', $event)">
            <!-- Tab 1: Tree View -->
            <v-tab-item>
              <v-card flat>
                <v-card-text>
                  <svg-viewer
                    :svg-content="svgContent"
                    :loading-svg="loadingSvg"
                    :svg-error="svgError"
                    :svg-loaded="svgLoaded"
                    @load-svg="$emit('load-svg')"
                    @zoom-in="$emit('zoom-in')"
                    @zoom-out="$emit('zoom-out')"
                    @reset-zoom="$emit('reset-zoom')"
                    @download-png="$emit('download-png')"
                  ></svg-viewer>
                </v-card-text>
              </v-card>
            </v-tab-item>
            
            <!-- Tab 2: JSON View -->
            <v-tab-item>
              <v-card flat>
                <v-card-text>
                  <json-metadata-viewer
                    :json-metadata="jsonMetadata"
                    :loading-json-metadata="loadingJsonMetadata"
                    :stats="stats"
                    :selected-language="selectedLanguage"
                    :changing-language="changingLanguage"
                    @update:selected-language="$emit('update:selected-language', $event)"
                    @change-language="$emit('change-language')"
                    @download-json="$emit('download-json', $event)"
                    @navigate-to-panel="$emit('navigate-to-panel', $event)"
                  ></json-metadata-viewer>
                </v-card-text>
              </v-card>
            </v-tab-item>
            
            <!-- Tab 3: Metadata Redefinition -->
            <v-tab-item>
              <v-card flat>
                <v-tabs :value="metadataRedefTab" @change="$emit('update:metadata-redef-tab', $event)">
                  <v-tab class="green--text text--darken-1">Methods Redefinition</v-tab>
                  <v-tab class="red--text text--darken-1">Conditions Redefinition</v-tab>
                </v-tabs>
                
                <v-tabs-items :value="metadataRedefTab" @change="$emit('update:metadata-redef-tab', $event)">
                  <!-- Methods Redefinition Tab -->
                  <v-tab-item>
                    <metadata-definition-table
                      title="Methods"
                      :data="methodsData"
                      :loading="loadingMethodsData"
                      :error="methodsError"
                      type="methods"
                      @refresh="$emit('refresh-metadata-definitions', 'methods')"
                      @edit-item="$emit('edit-metadata-item', $event, 'methods')"
                    ></metadata-definition-table>
                  </v-tab-item>
                  
                  <!-- Conditions Redefinition Tab -->
                  <v-tab-item>
                    <metadata-definition-table
                      title="Conditions"
                      :data="conditionsData"
                      :loading="loadingConditionsData"
                      :error="conditionsError"
                      type="conditions"
                      @refresh="$emit('refresh-metadata-definitions', 'conditions')"
                      @edit-item="$emit('edit-metadata-item', $event, 'conditions')"
                    ></metadata-definition-table>
                  </v-tab-item>
                </v-tabs-items>
              </v-card>
            </v-tab-item>
          </v-tabs-items>
        </v-card>
      </v-container>
    </div>
  `,
  components: {
    'svg-viewer': () => import('../shared/SvgViewer.js'),
    'json-metadata-viewer': () => import('../shared/JsonMetadataViewer.js'),
    'metadata-definition-table': () => import('../shared/MetadataDefinitionTable.js')
  },
  props: {
    metadataMainTab: Number,
    metadataRedefTab: Number,
    svgContent: String,
    loadingSvg: Boolean,
    svgError: String,
    svgLoaded: Boolean,
    jsonMetadata: Object,
    loadingJsonMetadata: Boolean,
    stats: Object,
    selectedLanguage: String,
    changingLanguage: Boolean,
    methodsData: Array,
    loadingMethodsData: Boolean,
    methodsError: String,
    conditionsData: Array,
    loadingConditionsData: Boolean,
    conditionsError: String
  }
}
