export default {
  name: 'LogsViewer',
  template: `
    <v-card class="modern-detail-card" elevation="0">
      <v-card-title class="section-title d-flex align-center">
        <v-icon left class="section-icon" color="primary" size="20">mdi-file-document-outline</v-icon>
        <span>Log Details</span>
        <v-spacer></v-spacer>
        <div class="d-flex align-center">
          <v-btn text color="warning" @click="$emit('clear-logs')" class="mr-2 modern-btn" v-if="logContent">
            <v-icon left small>mdi-delete</v-icon>
            Clear
          </v-btn>
          <v-btn text color="primary" @click="$emit('refresh-logs')" class="mr-2 modern-btn">
            <v-icon left small>mdi-refresh</v-icon>
            Refresh
          </v-btn>
          <v-btn text color="primary" @click="$emit('download-logs')" class="modern-btn" v-if="logContent">
            <v-icon left small>mdi-download</v-icon>
            Download
          </v-btn>
        </div>
      </v-card-title>
      
      <v-divider></v-divider>
      
      <v-card-text>
        <!-- Loading indicator -->
        <div v-if="logsLoading" class="text-center py-5">
          <v-progress-circular indeterminate color="primary"></v-progress-circular>
          <div class="mt-3">Loading logs...</div>
        </div>
        
        <!-- Error message -->
        <div v-else-if="logsError" class="text-center py-5">
          <v-icon color="error" size="64">mdi-alert-circle-outline</v-icon>
          <h3 class="mt-3 error--text">{{ logsError }}</h3>
          <v-btn color="primary" class="mt-4" @click="$emit('refresh-logs')">
            Try Again
          </v-btn>
        </div>
        
        <!-- Log content -->
        <div v-else-if="logContent" class="logs-container" v-html="logContent"></div>
        
        <!-- No logs available -->
        <div v-else class="text-center py-5">
          <v-icon size="64" color="grey lighten-1">mdi-file-document-outline</v-icon>
          <h3 class="mt-3 grey--text text--darken-1">No Logs Available</h3>
          <p class="grey--text">Execute tests to generate logs or upload an ODM file.</p>
        </div>
      </v-card-text>
    </v-card>
  `,
  props: {
    logContent: String,
    logsLoading: Boolean,
    logsError: String
  }
}
