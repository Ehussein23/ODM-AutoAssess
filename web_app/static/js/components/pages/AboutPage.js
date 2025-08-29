export default {
  name: 'AboutPage',
  template: `
    <div class="page-content  pl-2">
      <div class="page-title">
        <v-icon large color="primary">mdi-information-outline</v-icon>
        About ODM-AutoAssess
      </div>
      
      <div class="page-section">
        <v-row>
          <v-col cols="12">
            <v-card elevation="3">
              <v-tabs 
                v-model="activeTab" 
                background-color="primary" 
                dark
                centered
                grow
              >
                <v-tab>
                  <v-icon left>mdi-information</v-icon>
                  Overview
                </v-tab>
                <v-tab>
                  <v-icon left>mdi-play-circle</v-icon>
                  Getting Started
                </v-tab>
                <v-tab>
                  <v-icon left>mdi-map</v-icon>
                  User Guide
                </v-tab>
                <v-tab>
                  <v-icon left>mdi-cogs</v-icon>
                  Technical Info
                </v-tab>
              </v-tabs>
              
              <v-tabs-items v-model="activeTab">
                <!-- Overview Tab -->
                <v-tab-item>
                  <v-card-text class="pa-6">
                    <div class="text-center mb-6">
                      <v-icon size="80" color="primary">mdi-auto-fix</v-icon>
                      <h1 class="text-h3 primary--text mt-3">ODM-AutoAssess</h1>
                      <v-chip color="primary" text-color="white" large>
                        Version 2.0.0
                      </v-chip>
                    </div>
                    
                    <v-row>
                      <v-col cols="12" md="6">
                        <h3 class="text-h5 mb-3">
                          <v-icon left color="primary">mdi-target</v-icon>
                          What is ODM-AutoAssess?
                        </h3>
                        <p class="text-body-1">
                          ODM-AutoAssess is a comprehensive tool for validating and testing 
                          ODM (Operational Data Model) files used in clinical research. 
                          It automatically analyzes ODM structures, generates test cases, 
                          and validates data integrity through automated testing.
                        </p>
                        <p class="text-body-1">
                          The application streamlines the process of ODM quality assurance 
                          by providing visual representations of metadata structures, 
                          generating realistic test data, and executing validation rules.
                        </p>
                        
                        <div class="text-center mt-4">
                          <v-btn 
                            color="primary" 
                            large
                            @click="navigateToPage('home')"
                          >
                            <v-icon left>mdi-rocket-launch</v-icon>
                            Get Started
                          </v-btn>
                        </div>
                      </v-col>
                      
                      <v-col cols="12" md="6">
                        <h3 class="text-h5 mb-3">
                          <v-icon left color="primary">mdi-star</v-icon>
                          Key Benefits
                        </h3>
                        <v-list dense>
                          <v-list-item v-for="benefit in keyBenefits" :key="benefit">
                            <v-list-item-icon>
                              <v-icon color="success">mdi-check-circle</v-icon>
                            </v-list-item-icon>
                            <v-list-item-content>
                              <v-list-item-title>{{ benefit }}</v-list-item-title>
                            </v-list-item-content>
                          </v-list-item>
                        </v-list>
                      </v-col>
                    </v-row>
                  </v-card-text>
                </v-tab-item>
                
                <!-- Getting Started Tab -->
                <v-tab-item>
                  <v-card-text class="pa-6">
                    <h2 class="text-h4 mb-6 text-center">
                      <v-icon large left color="primary">mdi-rocket-launch</v-icon>
                      Getting Started with ODM-AutoAssess
                    </h2>
                    
                    <v-timeline align-top dense class="about-timeline">
                      <v-timeline-item
                        v-for="(step, index) in gettingStartedSteps"
                        :key="index"
                        :color="step.color"
                        :icon="step.icon"
                        fill-dot
                      >
                        <template v-slot:opposite>
                          <span class="headline font-weight-bold" :class="step.color + '--text'">
                            Step {{ index + 1 }}
                          </span>
                        </template>
                        <v-card class="elevation-2 about-step-card">
                          <v-card-title :class="step.color + ' white--text'">
                            <v-icon left dark>{{ step.icon }}</v-icon>
                            {{ step.title }}
                          </v-card-title>
                          <v-card-text>
                            <p class="text-body-1 mb-2">{{ step.description }}</p>
                            <v-chip 
                              v-for="tip in step.tips" 
                              :key="tip"
                              small 
                              outlined 
                              class="ma-1"
                            >
                              {{ tip }}
                            </v-chip>
                          </v-card-text>
                        </v-card>
                      </v-timeline-item>
                    </v-timeline>
                  </v-card-text>
                </v-tab-item>
                
                <!-- User Guide Tab -->
                <v-tab-item>
                  <v-card-text class="pa-6">
                    <h2 class="text-h4 mb-6 text-center">
                      <v-icon large left color="primary">mdi-compass</v-icon>
                      Application Features Guide
                    </h2>
                    
                    <v-expansion-panels multiple>
                      <v-expansion-panel
                        v-for="section in appSections"
                        :key="section.title"
                      >
                        <v-expansion-panel-header>
                          <div>
                            <v-icon :color="section.color" left>{{ section.icon }}</v-icon>
                            <span class="text-h6">{{ section.title }}</span>
                          </div>
                        </v-expansion-panel-header>
                        <v-expansion-panel-content>
                          <v-card flat>
                            <v-card-text>
                              <p class="text-body-1 mb-4">{{ section.description }}</p>
                              
                              <h4 class="text-h6 mb-3">Features:</h4>
                              <v-row>
                                <v-col 
                                  v-for="feature in section.features" 
                                  :key="feature.name"
                                  cols="12" 
                                  md="6"
                                >
                                  <v-card outlined class="mb-2 feature-card about-section-card">
                                    <v-card-text class="pa-3">
                                      <div class="d-flex align-center mb-2">
                                        <v-icon :color="feature.color" class="mr-2">{{ feature.icon }}</v-icon>
                                        <span class="font-weight-bold">{{ feature.name }}</span>
                                      </div>
                                      <p class="text-caption mb-0">{{ feature.description }}</p>
                                    </v-card-text>
                                  </v-card>
                                </v-col>
                              </v-row>
                              
                              <div class="text-center mt-4">
                                <v-btn 
                                  :color="section.color" 
                                  outlined
                                  @click="navigateToPage(section.navigationTarget)"
                                >
                                  <v-icon left>{{ section.icon }}</v-icon>
                                  Go to {{ section.title.split(' - ')[0] }}
                                </v-btn>
                              </div>
                            </v-card-text>
                          </v-card>
                        </v-expansion-panel-content>
                      </v-expansion-panel>
                    </v-expansion-panels>
                  </v-card-text>
                </v-tab-item>
                
                <!-- Technical Info Tab -->
                <v-tab-item>
                  <v-card-text class="pa-6">
                    <v-row>
                      <v-col cols="12" md="6">
                        <h3 class="text-h5 mb-3">
                          <v-icon left color="primary">mdi-school</v-icon>
                          Development Information
                        </h3>
                        <v-card outlined>
                          <v-card-text>
                            <p><strong>Institution:</strong> University of Heidelberg</p>
                            <p><strong>Department:</strong> Medical Informatics</p>
                            <p><strong>Project Type:</strong> Master's Thesis Project</p>
                            <p><strong>Year:</strong> 2025</p>
                            <p><strong>Purpose:</strong> Automated ODM validation and testing</p>
                          </v-card-text>
                        </v-card>
                      </v-col>
                      
                      <v-col cols="12" md="6">
                        <h3 class="text-h5 mb-3">
                          <v-icon left color="primary">mdi-code-tags</v-icon>
                          Technologies Used
                        </h3>
                        <div class="tech-chips">
                          <v-chip 
                            v-for="tech in technologies" 
                            :key="tech.name"
                            :color="tech.color"
                            text-color="white"
                            class="ma-1"
                          >
                            <v-icon left small>{{ tech.icon }}</v-icon>
                            {{ tech.name }}
                          </v-chip>
                        </div>
                      </v-col>
                    </v-row>
                    
                    <v-divider class="my-6"></v-divider>
                    
                    <v-row>
                      <v-col cols="12">
                        <h3 class="text-h5 mb-3">
                          <v-icon left color="primary">mdi-architecture</v-icon>
                          System Architecture
                        </h3>
                        <v-card outlined>
                          <v-card-text>
                            <v-row>
                              <v-col cols="12" md="4">
                                <h4 class="text-h6 mb-2">Frontend</h4>
                                <ul>
                                  <li>Vue.js 2 with Vuetify UI framework</li>
                                  <li>Responsive design for all devices</li>
                                  <li>Real-time updates and notifications</li>
                                  <li>Interactive data visualization</li>
                                </ul>
                              </v-col>
                              <v-col cols="12" md="4">
                                <h4 class="text-h6 mb-2">Backend</h4>
                                <ul>
                                  <li>Python Flask web framework</li>
                                  <li>Celery for asynchronous task processing</li>
                                  <li>XML parsing and validation engines</li>
                                  <li>Automated test execution system</li>
                                </ul>
                              </v-col>
                              <v-col cols="12" md="4">
                                <h4 class="text-h6 mb-2">Testing & Reports</h4>
                                <ul>
                                  <li>Selenium WebDriver for automation</li>
                                  <li>Allure Framework for reporting</li>
                                  <li>Multiple export formats (HTML, PDF, Word)</li>
                                  <li>Comprehensive logging system</li>
                                </ul>
                              </v-col>
                            </v-row>
                          </v-card-text>
                        </v-card>
                      </v-col>
                    </v-row>
                  </v-card-text>
                </v-tab-item>
              </v-tabs-items>
            </v-card>
          </v-col>
        </v-row>
      </div>
    </div>
  `,
  data() {
    return {
      activeTab: 0,
      keyBenefits: [
        'Automated ODM validation and testing',
        'Visual metadata structure representation',
        'Intelligent test case generation',
        'Multi-language support',
        'Comprehensive reporting system',
        'Export in multiple formats',
        'Real-time test execution monitoring'
      ],
      gettingStartedSteps: [
        {
          title: 'Upload Your ODM File',
          description: 'Navigate to the Home section and upload your ODM XML file. The system will validate the file structure and extract metadata information.',
          color: 'primary',
          icon: 'mdi-upload',
          tips: ['Supports ODM XML files', 'Automatic syntax validation', 'Instant feedback on errors']
        },
        {
          title: 'Explore Metadata Structure',
          description: 'Review the extracted metadata in the Metadata section. View forms, item groups, items, and their relationships through interactive tables and diagrams.',
          color: 'success',
          icon: 'mdi-database-search',
          tips: ['Interactive ER diagrams', 'Searchable tables', 'Multi-language support']
        },
        {
          title: 'Generate Test Cases',
          description: 'Create comprehensive test cases in the Test Cases section. Choose between AI-generated realistic data or random test data.',
          color: 'warning',
          icon: 'mdi-auto-fix',
          tips: ['AI-powered generation', 'Customizable test count', 'Realistic test data']
        },
        {
          title: 'Execute Automated Tests',
          description: 'Run Selenium-based automated tests to validate your ODM structure and data integrity. Monitor progress in real-time.',
          color: 'error',
          icon: 'mdi-play-circle',
          tips: ['Selenium automation', 'Real-time monitoring', 'Detailed logs']
        },
        {
          title: 'Review Results & Export',
          description: 'Analyze test results through Allure reports and export your data in various formats (HTML, PDF, Word, JSON).',
          color: 'info',
          icon: 'mdi-download',
          tips: ['Allure reports', 'Multiple formats', 'Comprehensive documentation']
        }
      ],
      appSections: [
        {
          title: 'Home - File Management',
          description: 'The Home section is your starting point for uploading and managing ODM files. Here you can see an overview of your uploaded file and system statistics.',
          color: 'primary',
          icon: 'mdi-home',
          navigationTarget: 'home',
          features: [
            {
              name: 'File Upload',
              description: 'Upload ODM XML files with drag-and-drop support',
              icon: 'mdi-upload',
              color: 'primary'
            },
            {
              name: 'File Validation',
              description: 'Automatic syntax validation and error reporting',
              icon: 'mdi-check-circle',
              color: 'success'
            },
            {
              name: 'ODM Statistics',
              description: 'Overview of forms, items, and metadata counts',
              icon: 'mdi-chart-bar',
              color: 'info'
            },
            {
              name: 'Language Selection',
              description: 'Choose display language for multi-language ODM files',
              icon: 'mdi-translate',
              color: 'secondary'
            }
          ]
        },
        {
          title: 'Metadata - Structure Analysis',
          description: 'Explore and analyze the structure of your ODM file through interactive tables and visual diagrams. View relationships between forms, item groups, and individual items.',
          color: 'success',
          icon: 'mdi-database',
          navigationTarget: 'metadata',
          features: [
            {
              name: 'Interactive Tables',
              description: 'Browse forms, item groups, items, and code lists',
              icon: 'mdi-table',
              color: 'primary'
            },
            {
              name: 'ER Diagrams',
              description: 'Visual representation of metadata relationships',
              icon: 'mdi-graph',
              color: 'success'
            },
            {
              name: 'Method & Condition Definitions',
              description: 'View and edit calculation methods and conditions',
              icon: 'mdi-function',
              color: 'warning'
            },
            {
              name: 'Metadata Export',
              description: 'Export metadata in JSON format for external use',
              icon: 'mdi-export',
              color: 'info'
            }
          ]
        },
        {
          title: 'Test Cases - Generation & Management',
          description: 'Generate, view, and manage test cases for your ODM structure. Create realistic test data and validate calculation rules.',
          color: 'warning',
          icon: 'mdi-format-list-checks',
          navigationTarget: 'test-cases',
          features: [
            {
              name: 'AI-Powered Generation',
              description: 'Generate realistic test data using AI algorithms',
              icon: 'mdi-brain',
              color: 'primary'
            },
            {
              name: 'Interactive Editing',
              description: 'Modify test case answers and see real-time recalculation',
              icon: 'mdi-pencil',
              color: 'success'
            },
            {
              name: 'Condition Validation',
              description: 'Automatic validation of conditional logic',
              icon: 'mdi-check-network',
              color: 'warning'
            },
            {
              name: 'Test Execution',
              description: 'Run automated Selenium tests on generated data',
              icon: 'mdi-play',
              color: 'error'
            }
          ]
        },
        {
          title: 'Documentation - Export Center',
          description: 'Export and download your ODM analysis in various formats. Choose from HTML, PDF, or Word formats with different content options including metadata, test cases, and calculation reports.',
          color: 'info',
          icon: 'mdi-download-multiple',
          navigationTarget: 'documentation',
          features: [
            {
              name: 'Multiple Export Formats',
              description: 'Export in HTML, PDF, or Word format',
              icon: 'mdi-file-export',
              color: 'primary'
            },
            {
              name: 'Flexible Content Selection',
              description: 'Choose between metadata only, test cases, or complete documentation',
              icon: 'mdi-format-list-checks',
              color: 'success'
            },
            {
              name: 'Calculation Reports',
              description: 'Detailed logs and calculation step documentation',
              icon: 'mdi-calculator',
              color: 'warning'
            },
            {
              name: 'Visual Diagrams',
              description: 'Export metadata tree view and ER diagrams as SVG',
              icon: 'mdi-file-tree',
              color: 'info'
            }
          ]
        }
      ],
      technologies: [
        { name: 'Python', color: 'blue', icon: 'mdi-language-python' },
        { name: 'Flask', color: 'green', icon: 'mdi-flask' },
        { name: 'Vue.js', color: 'success', icon: 'mdi-vuejs' },
        { name: 'Vuetify', color: 'indigo', icon: 'mdi-material-design' },
        { name: 'Selenium', color: 'orange', icon: 'mdi-robot' },
        { name: 'XML/ODM', color: 'purple', icon: 'mdi-xml' },
        { name: 'Allure', color: 'red', icon: 'mdi-chart-line' },
        { name: 'Celery', color: 'teal', icon: 'mdi-cogs' }
      ]
    }
  },
  methods: {
    navigateToPage(pageName) {
      this.$emit('navigate-to-page', pageName);
    }
  }
}
