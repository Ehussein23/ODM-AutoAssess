export default {
  name: 'HomePage',
  template: `
    <div class="page-content  pl-2">
      <div class="page-title d-flex justify-space-between align-center">
        <div>
          <v-icon large>mdi-home</v-icon>
          Home
        </div>

      </div>
      

      
      <!-- ODM Import Section -->
      <file-upload-component 
        :is-uploading="isUploading"
        :upload-progress="uploadProgress"
        :upload-error="uploadError"
        :upload-success="uploadSuccess"
        @file-selected="$emit('file-selected', $event)"
        @file-removed="$emit('file-removed')"
        @upload-file="$emit('upload-file', $event)"
        @cancel-upload="$emit('cancel-upload')"
        @upload-error="$emit('upload-error', $event)"
      ></file-upload-component>
      
      <!-- ODM Overview Section -->
      <v-card flat :class="[darkMode ? 'dark-header' : 'light-header']" class="section-header">
        <v-card-title>ODM Overview</v-card-title>
      </v-card>
      
      <v-container fluid class="px-4">
        <!-- Statistik-Karten -->
        <statistics-cards :stats="stats"></statistics-cards>

        <!-- Metadata Structure und ODM Information -->
        <v-row align="stretch">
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
      </v-container>

    </div>
  `,
  components: {
    'file-upload-component': () => import('../shared/FileUpload.js'),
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
      return this.odmInfo && Object.keys(this.odmInfo).length > 0;
    }
  },
  methods: {
    async handleFileUpload() {
      if (!this.selectedFile) {
        this.$emit('show-snackbar', 'Please select a file first.', 'warning');
        return;
      }
      
      const confirmed = await this.$parent.showConfirmDialog({
        title: 'Upload File',
        message: `Are you sure you want to upload "${this.selectedFile.name}"? This will process the ODM file and extract metadata.`,
        icon: 'mdi-upload',
        iconColor: 'primary',
        confirmText: 'Upload'
      });
      
      if (!confirmed) return;
      
      this.$emit('upload-file');
    }
  }
}
