/**
 * Login Page Component
 * Modern Vue.js component for user authentication
 */

export default {
  name: 'LoginPage',
  template: `
    <div class="auth-background d-flex align-center">
      <v-container>
        <v-row justify="center">
          <v-col cols="12" sm="8" md="6" lg="4">
            <v-card class="auth-card elevation-12">
              <!-- Auth Header -->
              <v-card-title class="auth-header pa-6 text-center justify-center">
                <div>
                  <v-icon size="48" color="white" class="mb-4">mdi-login</v-icon>
                  <h3 class="white--text mb-2">Welcome Back</h3>
                  <p class="white--text mb-0">Sign in to your account</p>
                </div>
              </v-card-title>
              
              <v-card-text class="pa-6">
                <!-- Flash messages removed - using main app snackbar instead -->
                
                <v-form ref="form" v-model="valid" @submit.prevent="submitForm">
                  <v-text-field
                    v-model="form.username"
                    label="Username or Email"
                    prepend-icon="mdi-account"
                    outlined
                    required
                    :rules="[rules.required]"
                    class="mb-4"
                  ></v-text-field>
                  
                  <v-text-field
                    v-model="form.password"
                    label="Password"
                    prepend-icon="mdi-lock"
                    type="password"
                    outlined
                    required
                    :rules="[rules.required]"
                    class="mb-4"
                  ></v-text-field>
                  
                  <v-checkbox
                    v-model="form.remember_me"
                    label="Remember me"
                    color="primary"
                    class="mb-4"
                  ></v-checkbox>
                  
                  <v-btn
                    type="submit"
                    color="primary"
                    large
                    block
                    :loading="loading"
                    :disabled="!valid"
                    class="mb-3"
                  >
                    <v-icon left>mdi-login</v-icon>
                    Sign In
                  </v-btn>
                  
                  <v-btn
                    color="secondary"
                    large
                    block
                    outlined
                    @click="$emit('navigate', 'register')"
                    class="mb-4"
                  >
                    <v-icon left>mdi-account-plus</v-icon>
                    Create Account
                  </v-btn>
                </v-form>
                
                <div class="text-center">
                  <a @click="$emit('navigate', 'forgot-password')" class="primary--text text-decoration-none">
                    <v-icon size="16">mdi-help-circle</v-icon>
                    Forgot your password?
                  </a>
                </div>
              </v-card-text>
            </v-card>
            
            <!-- Back to Home Button -->
            <div class="text-center mt-4">
              <v-btn
                outlined
                color="white"
                @click="$emit('navigate-to-page', 'start')"
                class="home-back-btn"
              >
                <v-icon left>mdi-home</v-icon>
                Back to Home
              </v-btn>
            </div>
          </v-col>
        </v-row>
      </v-container>
    </div>
  `,
  data() {
    return {
      valid: false,
      loading: false,
      form: {
        username: '',
        password: '',
        remember_me: false
      },
      rules: {
        required: value => !!value || 'This field is required'
      }
    };
  },
  methods: {
    async submitForm() {
      if (!this.$refs.form.validate()) {
        return;
      }
      
      this.loading = true;
      
      // Real authentication with backend API
      try {
        const response = await fetch('/auth/login', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(this.form)
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
          // Use user data from backend response
          const userData = data.user || {
            username: this.form.username,
            email: this.form.username.includes('@') ? this.form.username : `${this.form.username}@example.com`
          };
          
          // Show success message from backend
          this.$emit('show-snackbar', data.message, 'success');
          
          // Emit success event to parent with user data
          this.$emit('login-success', userData);
        } else {
          this.$emit('show-snackbar', data.message || 'Login failed', 'error');
        }
      } catch (error) {
        console.error('Login error:', error);
        this.$emit('show-snackbar', 'An error occurred during login', 'error');
      } finally {
        this.loading = false;
      }
    }
  }
};