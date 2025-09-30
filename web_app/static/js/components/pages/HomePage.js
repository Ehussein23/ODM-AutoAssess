export default {
  name: 'HomePage',
  template: `
    <div class="page-content px-2">
      <div class="page-title d-flex justify-space-between align-center">
        <div>
          <v-icon large>mdi-home</v-icon>
          Home
        </div>

      </div>
      

      
      <!-- Modern Upload Section - Show only when no ODM file -->
      <modern-upload
        v-if="!hasData"
        @upload-success="handleUploadSuccess"
        @upload-data="handleUploadData"
        @navigate-to-about="$emit('navigate-to-page', 'about')"
      ></modern-upload>
      
      <!-- ODM Overview Section - Show only when ODM file is loaded -->
      <v-card v-if="hasData" class="odm-overview-card mb-4" elevation="3">
        <v-card-title class="pb-2">
          <v-icon class="mr-2">mdi-chart-box-outline</v-icon>
          ODM Overview
        </v-card-title>
        <v-card-text class="pt-0">
          <!-- Statistics Cards -->
          <statistics-cards 
            :stats="stats"
            @navigate-to-metadata="handleNavigateToMetadata"
          ></statistics-cards>
        </v-card-text>
      </v-card>
      
      <!-- Metadata Structure und ODM Information - Show only when ODM file is loaded -->
      <v-row v-if="hasData" align="stretch" class="mt-4 mx-0">
        <v-col cols="12" md="6" class="d-flex">
          <metadata-structure-card 
            :odm-info="odmInfo"
            @show-metadata-dialog="$emit('show-metadata-dialog')"
            class="flex-grow-1"
          />
        </v-col>
        
        <v-col cols="12" md="6" class="d-flex">
          <odm-info-card 
            :odm-info="odmInfo"
            class="flex-grow-1"
          />
        </v-col>
      </v-row>

    </div>
  `,
  components: {
    'modern-upload': () => import('../shared/ModernUpload.js'),
    'statistics-cards': () => import('../shared/StatisticsCards.js'),
    'metadata-structure-card': () => import('../shared/MetadataStructureCard.js'),
    'odm-info-card': () => import('../shared/OdmInfoCard.js')
  },
  props: {
    odmInfo: {
      type: Object,
      default: () => ({})
    },
    stats: {
      type: Object,
      default: () => ({})
    },
    darkMode: Boolean,
    isUploading: Boolean,
    uploadProgress: Number,
    uploadError: String,
    uploadSuccess: Boolean
  },
  data() {
    return {
    }
  },
  computed: {
    hasData() {
      return this.odmInfo && this.odmInfo.fileOID && this.odmInfo.fileOID.trim() !== '';
    }
  },
  methods: {
    handleUploadSuccess() {
      // Show success message
      this.$emit('show-snackbar', 'ODM file uploaded and processed successfully!', 'success');
    },
    
    handleUploadData(data) {
      // Update the parent component with the uploaded data
      this.$emit('update-odm-data', data);
    },
    
    handleNavigateToMetadata(navigationData) {
      console.log('HomePage handling navigation to metadata:', navigationData);
      
      // Navigate to metadata page with specific panel
      this.$emit('navigate-to-page', 'metadata');
      
      // Wait a tick for the page to load, then navigate to the panel
      this.$nextTick(() => {
        console.log('HomePage emitting navigate-to-panel:', navigationData.panel);
        this.$emit('navigate-to-panel', navigationData.panel);
      });
    }
  }
}
