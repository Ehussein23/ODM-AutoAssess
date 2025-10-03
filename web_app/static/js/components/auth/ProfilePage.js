/**
 * Profile Page Component
 * Modern Vue.js component for user profile management
 */

export default {
  name: 'ProfilePage',
  props: {
    user: {
      type: Object,
      required: true
    },
    projects: {
      type: Array,
      default: () => []
    }
  },
  template: `
    <div class="auth-background d-flex align-center">
      <v-container>
        <v-row justify="center">
          <v-col cols="12" md="10" lg="8">
            <v-card class="profile-card elevation-12">
              <!-- Profile Header -->
              <v-card-title class="profile-header pa-6 text-center">
                <div class="w-100">
                  <v-avatar size="80" class="user-avatar mb-4">
                    <v-icon size="40">mdi-account</v-icon>
                  </v-avatar>
                  <h2 class="white--text mb-2">{{ user.username }}</h2>
                  <p v-if="user.email" class="white--text mb-0">
                    <v-icon color="white" class="mr-2">mdi-email</v-icon>
                    {{ user.email }}
                  </p>
                </div>
              </v-card-title>
              
              <v-card-text class="pa-6">

                
                <!-- Statistics Row -->
                <v-row class="mb-6">
                  <v-col cols="12" md="4">
                    <v-card class="stat-card pa-4 text-center">
                      <div class="stat-number">{{ projects.length }}</div>
                      <div class="text--secondary">Projects</div>
                    </v-card>
                  </v-col>
                  <v-col cols="12" md="4">
                    <v-card class="stat-card pa-4 text-center">
                      <div class="stat-number">{{ activeProjectsCount }}</div>
                      <div class="text--secondary">Active Projects</div>
                    </v-card>
                  </v-col>
                  <v-col cols="12" md="4">
                    <v-card class="stat-card pa-4 text-center">
                      <div class="stat-number">{{ lastActivity }}</div>
                      <div class="text--secondary">Last Activity</div>
                    </v-card>
                  </v-col>
                </v-row>
                
                <!-- Projects Section -->
                <v-card class="mb-6">
                  <v-card-title class="primary--text">
                    <v-icon color="primary" class="mr-2">mdi-folder-multiple</v-icon>
                    Your Projects
                  </v-card-title>
                  <v-divider></v-divider>
                  <div v-if="projects.length > 0">
                    <div 
                      v-for="(project, index) in projects" 
                      :key="project.id"
                      class="project-item pa-4"
                    >
                      <v-row align="center">
                        <v-col cols="12" md="8">
                          <div class="project-name mb-1">{{ project.project_name }}</div>
                          <div v-if="project.odm_filename" class="text--secondary mb-1">
                            <v-icon size="16" class="mr-1">mdi-file-document</v-icon>
                            {{ project.odm_filename }}
                          </div>
                          <div class="text--secondary caption">
                            <v-icon size="16" class="mr-1">mdi-calendar</v-icon>
                            Created: {{ formatDate(project.created_at) }}
                            <span v-if="project.updated_at && project.updated_at !== project.created_at">
                              | Updated: {{ formatDate(project.updated_at) }}
                            </span>
                          </div>
                        </v-col>
                        <v-col cols="12" md="4" class="text-right">
                          <v-btn 
                            small 
                            color="primary" 
                            class="mr-2" 
                            @click="loadProject(project.id)"
                            :loading="loadingProject === project.id"
                          >
                            <v-icon left size="16">mdi-folder-open</v-icon>
                            Load
                          </v-btn>
                          <v-btn 
                            small 
                            color="error" 
                            @click="confirmDeleteProject(project)"
                          >
                            <v-icon size="16">mdi-delete</v-icon>
                          </v-btn>
                        </v-col>
                      </v-row>
                      <v-divider v-if="index < projects.length - 1"></v-divider>
                    </div>
                  </div>
                  <v-card-text v-else class="text-center text--secondary py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-folder-plus</v-icon>
                    <p class="headline font-weight-light">No projects yet</p>
                    <p>Upload an ODM file to get started!</p>
                  </v-card-text>
                </v-card>
                
                <!-- Account Actions Section -->
                <v-card>
                  <v-card-title class="primary--text">
                    <v-icon color="primary" class="mr-2">mdi-cog</v-icon>
                    Account Actions
                  </v-card-title>
                  <v-divider></v-divider>
                  <v-card-text class="pa-6">
                    <v-row>
                      <v-col cols="12" md="6">
                        <v-btn color="primary" block large class="mb-3" @click="goToDashboard">
                          <v-icon left>mdi-home</v-icon>
                          Go to Dashboard
                        </v-btn>
                      </v-col>
                      <v-col cols="12" md="6">
                        <v-btn color="secondary" block large class="mb-3" @click="changePassword">
                          <v-icon left>mdi-key</v-icon>
                          Change Password
                        </v-btn>
                      </v-col>
                    </v-row>
                    <v-row>
                      <v-col cols="12" md="6">
                        <v-btn color="error" block large @click="confirmLogout">
                          <v-icon left>mdi-logout</v-icon>
                          Logout
                        </v-btn>
                      </v-col>
                      <v-col cols="12" md="6">
                        <v-btn color="error" outlined block large @click="confirmClearAllData">
                          <v-icon left>mdi-delete-sweep</v-icon>
                          Clear All Data
                        </v-btn>
                      </v-col>
                    </v-row>
                  </v-card-text>
                </v-card>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>
      </v-container>
      
      <!-- Confirmation Dialogs -->
      <v-dialog v-model="confirmDialog.show" max-width="400">
        <v-card>
          <v-card-title class="headline">{{ confirmDialog.title }}</v-card-title>
          <v-card-text>{{ confirmDialog.message }}</v-card-text>
          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn text @click="confirmDialog.show = false">Cancel</v-btn>
            <v-btn 
              :color="confirmDialog.color" 
              @click="confirmDialog.action"
              :loading="confirmDialog.loading"
            >
              {{ confirmDialog.confirmText }}
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>
    </div>
  `,
  data() {
    return {

      loadingProject: null,
      confirmDialog: {
        show: false,
        title: '',
        message: '',
        confirmText: 'Confirm',
        color: 'primary',
        action: null,
        loading: false
      }
    };
  },
  computed: {
    activeProjectsCount() {
      return this.projects.filter(p => p.is_active).length;
    },
    
    lastActivity() {
      if (this.projects.length === 0) return 'N/A';
      const latest = this.projects[0];
      return latest.updated_at ? this.formatDate(latest.updated_at) : 'N/A';
    }
  },
  methods: {
    formatDate(dateString) {
      if (!dateString) return 'Unknown';
      return dateString.split('T')[0];
    },
    
    async loadProject(projectId) {
      this.loadingProject = projectId;
      try {
        // Implementation for loading a specific project
        this.$emit('show-snackbar', `Loading project ${projectId} - This feature will be implemented`, 'info');
      } catch (error) {
        this.$emit('show-snackbar', 'Error loading project', 'error');
      } finally {
        this.loadingProject = null;
      }
    },
    
    confirmDeleteProject(project) {
      this.confirmDialog = {
        show: true,
        title: 'Delete Project',
        message: `Are you sure you want to delete "${project.project_name}"? This action cannot be undone.`,
        confirmText: 'Delete',
        color: 'error',
        action: () => this.deleteProject(project.id),
        loading: false
      };
    },
    
    async deleteProject(projectId) {
      this.confirmDialog.loading = true;
      try {
        // Implementation for deleting a project
        this.$emit('show-snackbar', `Deleting project ${projectId} - This feature will be implemented`, 'info');
        this.confirmDialog.show = false;
      } catch (error) {
        this.$emit('show-snackbar', 'Error deleting project', 'error');
      } finally {
        this.confirmDialog.loading = false;
      }
    },
    
    changePassword() {
      this.$emit('navigate', 'forgot-password');
    },
    
    goToDashboard() {
      this.$emit('go-dashboard');
    },
    
    confirmLogout() {
      this.confirmDialog = {
        show: true,
        title: 'Logout',
        message: 'Are you sure you want to logout?',
        confirmText: 'Logout',
        color: 'error',
        action: () => this.logout(),
        loading: false
      };
    },
    
    async logout() {
      this.confirmDialog.loading = true;
      try {
        const response = await fetch('/auth/logout', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          }
        });
        const data = await response.json();
        
        if (data.status === 'success') {
          window.location.reload();
        } else {
          this.$emit('show-snackbar', 'Logout failed: ' + data.message, 'error');
        }
      } catch (error) {
        console.error('Logout error:', error);
        this.$emit('show-snackbar', 'An error occurred during logout', 'error');
      } finally {
        this.confirmDialog.loading = false;
        this.confirmDialog.show = false;
      }
    },
    
    confirmClearAllData() {
      this.confirmDialog = {
        show: true,
        title: 'Clear All Data',
        message: 'Are you sure you want to clear all your data? This will delete all projects and cannot be undone.',
        confirmText: 'Clear All',
        color: 'error',
        action: () => this.clearAllData(),
        loading: false
      };
    },
    
    async clearAllData() {
      this.confirmDialog.loading = true;
      try {
        // Implementation for clearing all user data
        this.$emit('show-snackbar', 'Clear all data - This feature will be implemented', 'info');
        this.confirmDialog.show = false;
      } catch (error) {
        this.$emit('show-snackbar', 'Error clearing data', 'error');
      } finally {
        this.confirmDialog.loading = false;
      }
    }
  }
};