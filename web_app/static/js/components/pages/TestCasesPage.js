export default {
  name: 'TestCasesPage',
  template: `
    <div class="page-content px-2">
      <div class="page-title">
        <v-icon large>mdi-format-list-checks</v-icon>
        Test Cases
      </div>
      
      <div class="page-section">
        <!-- Test Cases Controls -->
        <test-cases-controls
          v-if="odmInfo.fileOID"
          :num-test-cases="numTestCases"
          :generating-test-cases="generatingTestCases"
          :test-running="testRunning"
          :generating-report="generatingReport"
          :test-button-disabled="testButtonDisabled"
          :allure-button-disabled="allureButtonDisabled"
          :test-cases-error="testCasesError"
          @generate-test-cases="$emit('generate-test-cases', $event)"
          @run-selenium-tests="$emit('run-selenium-tests')"
          @run-allure-server="$emit('run-allure-server')"
          @update:num-test-cases="$emit('update:num-test-cases', $event)"
        ></test-cases-controls>
        
        <!-- Test Cases Tabs -->
        <test-cases-tabs
          v-if="(hasTestCases || recalculatedTestCases) && odmInfo.fileOID"
          :test-cases-tab="testCasesTab"
          :test-cases-data="testCasesData"
          :recalculated-test-cases="recalculatedTestCases"
          :has-test-cases="hasTestCases"
          :log-content="logContent"
          :logs-loading="logsLoading"
          :logs-error="logsError"
          @update:test-cases-tab="$emit('update:test-cases-tab', $event)"
          @show-item-details="$emit('show-item-details', $event)"
          @refresh-logs="$emit('refresh-logs')"
          @download-logs="$emit('download-logs')"
          @clear-logs="$emit('clear-logs')"
        ></test-cases-tabs>
        
        <!-- Empty State: No ODM File Uploaded -->
        <empty-state
          v-if="!odmInfo.fileOID"
          icon="mdi-upload"
          title="No ODM File Uploaded"
          description="Please upload an ODM file first to start working with test cases."
          button-text="GO TO UPLOAD"
          @button-click="$emit('go-to-upload')"
        ></empty-state>
        
        <!-- Empty State: ODM File Uploaded but No Test Cases Generated -->
        <empty-state
          v-if="odmInfo.fileOID && !hasTestCases && !recalculatedTestCases && !generatingTestCases"
          icon="mdi-file-document-plus"
          title="No Test Cases Generated"
          description="Your ODM file has been uploaded successfully. Click 'Generate Test Cases' above to create test cases based on your metadata."
          button-text="GENERATE TEST CASES"
          @button-click="$emit('generate-test-cases', 50)"
        ></empty-state>
      </div>
    </div>
  `,
  components: {
    'test-cases-controls': () => import('../shared/TestCasesControls.js'),
    'test-cases-tabs': () => import('../shared/TestCasesTabs.js'),
    'empty-state': () => import('../shared/EmptyState.js')
  },
  props: {
    odmInfo: Object,
    numTestCases: Number,
    generatingTestCases: Boolean,
    testRunning: Boolean,
    generatingReport: Boolean,
    testButtonDisabled: Boolean,
    allureButtonDisabled: Boolean,
    testCasesError: String,
    hasTestCases: Boolean,
    recalculatedTestCases: Array,
    testCasesTab: Number,
    testCasesData: Array,
    logContent: String,
    logsLoading: Boolean,
    logsError: String
  }
}
