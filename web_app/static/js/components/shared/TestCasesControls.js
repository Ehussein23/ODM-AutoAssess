export default {
  name: 'TestCasesControls',
  template: `
    <div class="test-cases-controls mb-4">
      <v-row align="baseline">
        <v-col cols="12" sm="6" md="4" lg="3">
          <v-text-field
            :value="numTestCases"
            @input="$emit('update:num-test-cases', $event)"
            label="Number of Test-Cases"
            type="number"
            min="1"
            max="30"
            outlined
            dense
            :rules="[
              v => !!v || 'Please enter a number',
              v => Number.isInteger(+v) || 'Only whole numbers are allowed',
              v => v > 0 || 'Only positive numbers are allowed',
              v => v <= 30 || 'Maximum 30 is allowed'
            ]"
          ></v-text-field>
        </v-col>
        <v-col cols="auto">
          <v-btn
            color="primary"
            :loading="generatingTestCases"
            :disabled="generatingTestCases"
            @click="$emit('generate-test-cases', numTestCases)"
          >
            Generate test-cases
          </v-btn>
        </v-col>
        <v-col cols="auto">
          <v-btn
            color="success"
            :loading="testRunning"
            :disabled="testButtonDisabled"
            @click="$emit('run-selenium-tests')"
            class="ml-2"
          >
            <v-icon left>mdi-play-circle</v-icon>
            Execution in IMI-EDC
          </v-btn>
        </v-col>
        <v-col cols="auto">
          <v-btn
            color="info"
            :loading="generatingReport"
            :disabled="allureButtonDisabled"
            @click="$emit('run-allure-server')"
            class="ml-2"
          >
            <v-icon left>mdi-file-document-outline</v-icon>
            Generate Test Reports
          </v-btn>
        </v-col>
      </v-row>
      <v-alert
        v-if="testCasesError"
        type="error"
        dense
        dismissible
        class="mt-2"
      >
        {{ testCasesError }}
      </v-alert>
    </div>
  `,
  props: {
    numTestCases: Number,
    generatingTestCases: Boolean,
    testRunning: Boolean,
    generatingReport: Boolean,
    testButtonDisabled: Boolean,
    allureButtonDisabled: Boolean,
    testCasesError: String
  }
}
