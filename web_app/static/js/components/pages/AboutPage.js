export default {
  name: 'AboutPage',
  template: `
    <div class="page-content">
      <div class="page-title">
        <v-icon large color="primary">mdi-information-outline</v-icon>
        About ODM-AutoAssess
      </div>
      
      <div class="page-section">
        <v-row>
          <v-col cols="12" md="8" offset-md="2">
            <v-card class="about-card" elevation="3">
              <v-card-title class="text-h4 primary--text text-center">
                <v-icon large left color="primary">mdi-auto-fix</v-icon>
                ODM-AutoAssess
              </v-card-title>
              
              <v-card-text class="pa-6">
                <div class="text-center mb-6">
                  <v-chip color="primary" text-color="white" large>
                    Version 1.0.0
                  </v-chip>
                </div>
                
                <v-row>
                  <v-col cols="12" md="6">
                    <h3 class="text-h5 mb-3">
                      <v-icon left color="primary">mdi-target</v-icon>
                      Purpose
                    </h3>
                    <p class="text-body-1">
                      ODM-AutoAssess is an automated tool for validation and assessment 
                      of ODM (Operational Data Model) files. It generates test cases, 
                      performs validations, and creates comprehensive reports.
                    </p>
                  </v-col>
                  
                  <v-col cols="12" md="6">
                    <h3 class="text-h5 mb-3">
                      <v-icon left color="primary">mdi-feature-search</v-icon>
                      Features
                    </h3>
                    <v-list dense>
                      <v-list-item v-for="feature in features" :key="feature">
                        <v-list-item-icon>
                          <v-icon color="success">mdi-check-circle</v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title>{{ feature }}</v-list-item-title>
                        </v-list-item-content>
                      </v-list-item>
                    </v-list>
                  </v-col>
                </v-row>
                
                <v-divider class="my-6"></v-divider>
                
                <v-row>
                  <v-col cols="12" md="6">
                    <h3 class="text-h5 mb-3">
                      <v-icon left color="primary">mdi-school</v-icon>
                      Developed at
                    </h3>
                    <p class="text-body-1">
                      University of Heidelberg<br>
                      Medical Informatics<br>
                      Master's Project 2024
                    </p>
                  </v-col>
                  
                  <v-col cols="12" md="6">
                    <h3 class="text-h5 mb-3">
                      <v-icon left color="primary">mdi-code-tags</v-icon>
                      Technologies
                    </h3>
                    <div class="tech-chips">
                      <v-chip 
                        v-for="tech in technologies" 
                        :key="tech.name"
                        :color="tech.color"
                        text-color="white"
                        small
                        class="ma-1"
                      >
                        <v-icon left small>{{ tech.icon }}</v-icon>
                        {{ tech.name }}
                      </v-chip>
                    </div>
                  </v-col>
                </v-row>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>
      </div>
    </div>
  `,
  data() {
    return {
      features: [
        'ODM File Upload and Validation',
        'Automatic Test Case Generation',
        'Metadata Structure Visualization',
        'Interactive Test Execution',
        'Comprehensive Report Generation',
        'Multi-Format Export (HTML, PDF, Word)',
        'Allure Test Reports',
        'Multi-Language Support'
      ],
      technologies: [
        { name: 'Python', color: 'blue', icon: 'mdi-language-python' },
        { name: 'Flask', color: 'green', icon: 'mdi-flask' },
        { name: 'Vue.js', color: 'success', icon: 'mdi-vuejs' },
        { name: 'Vuetify', color: 'indigo', icon: 'mdi-material-design' },
        { name: 'Selenium', color: 'orange', icon: 'mdi-robot' },
        { name: 'XML/ODM', color: 'purple', icon: 'mdi-xml' }
      ]
    }
  }
}
