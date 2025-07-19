export default {
  name: 'TestCasesTabs',
  template: `
    <div>
      <v-tabs :value="testCasesTab" @change="$emit('update:test-cases-tab', $event)">
        <v-tab>Original Test Cases</v-tab>
        <v-tab v-if="recalculatedTestCases">Recalculated Test Cases</v-tab>
        <v-tab>Calculation Report</v-tab>
      </v-tabs>
      
      <v-tabs-items :value="testCasesTab" @change="$emit('update:test-cases-tab', $event)">
        <!-- Original Test Cases Tab -->
        <v-tab-item>
          <v-card flat class="section-header">
            <v-card-title>Original Test Cases Overview</v-card-title>
          </v-card>
          
          <div v-if="hasTestCases" class="test-cases-content pa-4">
            <test-case-table 
              :test-cases="testCasesData"
              @show-item-details="$emit('show-item-details', $event)"
            ></test-case-table>
          </div>
        </v-tab-item>
        
        <!-- Recalculated Test Cases Tab -->
        <v-tab-item v-if="recalculatedTestCases">
          <v-card flat class="section-header">
            <v-card-title>Recalculated Test Cases Overview</v-card-title>
          </v-card>
          
          <div class="test-cases-content pa-4">
            <test-case-table 
              :test-cases="recalculatedTestCases"
              :is-recalculated="true"
            ></test-case-table>
          </div>
        </v-tab-item>
        
        <!-- Execution Logs Tab -->
        <v-tab-item>
          <v-card flat class="section-header">
            <v-card-title>Test calculation report</v-card-title>
          </v-card>
          
          <div class="pa-4">
            <logs-viewer
              :log-content="logContent"
              :logs-loading="logsLoading"
              :logs-error="logsError"
              @refresh-logs="$emit('refresh-logs')"
              @download-logs="$emit('download-logs')"
              @clear-logs="$emit('clear-logs')"
            ></logs-viewer>
          </div>
        </v-tab-item>
      </v-tabs-items>
    </div>
  `,
  components: {
    'test-case-table': () => import('./TestCaseTable.js'),
    'logs-viewer': () => import('./LogsViewer.js')
  },
  props: {
    testCasesTab: Number,
    testCasesData: Array,
    recalculatedTestCases: Array,
    hasTestCases: Boolean,
    logContent: String,
    logsLoading: Boolean,
    logsError: String
  }
}
