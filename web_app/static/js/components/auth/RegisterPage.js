/**
 * Register Page Component
 * Modern Vue.js component for user registration
 */

export default {
  name: 'RegisterPage',
  template: `
    <div class="auth-background d-flex align-center">
      <v-container>
        <!-- Back to Home Button -->
        <v-row class="mb-4">
          <v-col cols="12" class="text-center">
            <v-btn
              outlined
              color="white"
              @click="$emit('navigate-to-page', 'start')"
              class="home-back-btn"
            >
              <v-icon left>mdi-home</v-icon>
              Back to Home
            </v-btn>
          </v-col>
        </v-row>
        
        <v-row justify="center">
          <v-col cols="12" sm="8" md="6" lg="4">
            <v-card class="auth-card" elevation="24">
              <!-- Header -->
              <v-card-title class="auth-header white--text justify-center py-8">
                <div class="text-center">
                  <v-icon size="64" color="white" class="mb-4">mdi-account-plus</v-icon>
                  <h3 class="white--text mb-2">Create Account</h3>
                  <p class="white--text mb-0">Join ODM AutoAssess today</p>
                </div>
              </v-card-title>
              
              <v-card-text class="pa-6">
                <!-- Flash messages removed - using main app snackbar instead -->
                
                <v-form ref="form" v-model="valid" @submit.prevent="submitForm">
                  <v-row>
                    <v-col cols="12" md="6">
                      <v-text-field
                        v-model="form.username"
                        label="Username *"
                        prepend-icon="mdi-account"
                        outlined
                        dense
                        color="primary"
                        :rules="[rules.required, rules.minLength(3)]"
                        hint="At least 3 characters"
                        persistent-hint
                        class="mb-4"
                      ></v-text-field>
                    </v-col>
                    <v-col cols="12" md="6">
                      <v-text-field
                        v-model="form.email"
                        label="Email Address *"
                        prepend-icon="mdi-email"
                        type="email"
                        outlined
                        dense
                        color="primary"
                        :rules="[rules.required, rules.email]"
                        hint="We'll never share your email"
                        persistent-hint
                        class="mb-4"
                      ></v-text-field>
                    </v-col>
                  </v-row>
                  
                  <v-row>
                    <v-col cols="12" md="6">
                      <v-text-field
                        v-model="form.password"
                        label="Password *"
                        prepend-icon="mdi-lock"
                        type="password"
                        outlined
                        dense
                        color="primary"
                        :rules="[rules.required, rules.minLength(6)]"
                        hint="At least 6 characters"
                        persistent-hint
                        class="mb-4"
                      ></v-text-field>
                    </v-col>
                    <v-col cols="12" md="6">
                      <v-text-field
                        v-model="form.confirm_password"
                        label="Confirm Password *"
                        prepend-icon="mdi-lock-check"
                        type="password"
                        outlined
                        dense
                        color="primary"
                        :rules="[rules.required, rules.passwordMatch]"
                        class="mb-4"
                      ></v-text-field>
                    </v-col>
                  </v-row>
                  
                  <v-select
                    v-model="form.security_question"
                    :items="securityQuestions"
                    label="Security Question *"
                    prepend-icon="mdi-help-circle"
                    outlined
                    dense
                    color="primary"
                    :rules="[rules.required]"
                    hint="Used for password recovery"
                    persistent-hint
                    class="mb-4"
                  ></v-select>
                  
                  <v-text-field
                    v-model="form.security_answer"
                    label="Security Answer *"
                    prepend-icon="mdi-key"
                    outlined
                    dense
                    color="primary"
                    :rules="[rules.required, rules.minLength(2)]"
                    hint="Keep this answer safe - you'll need it to recover your password"
                    persistent-hint
                    class="mb-4"
                  ></v-text-field>
                  
                  <v-btn
                    type="submit"
                    color="success"
                    large
                    block
                    :loading="loading"
                    :disabled="!valid"
                    class="mb-3"
                  >
                    <v-icon left>mdi-account-plus</v-icon>
                    Create Account
                  </v-btn>
                  
                  <v-btn
                    color="primary"
                    large
                    block
                    outlined
                    @click="$emit('navigate', 'login')"
                  >
                    <v-icon left>mdi-login</v-icon>
                    Already have an account? Sign In
                  </v-btn>
                </v-form>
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
        email: '',
        password: '',
        confirm_password: '',
        security_question: '',
        security_answer: ''
      },

      securityQuestions: [
        "What was the name of your first pet?",
        "What was your mother's maiden name?",
        "What city were you born in?",
        "What was the name of your first school?",
        "What was your childhood nickname?",
        "What is your favorite book?",
        "What was the make of your first car?",
        "What is your favorite movie?",
        "What was the name of your best friend in childhood?",
        "What street did you grow up on?"
      ],
      rules: {
        required: value => !!value || 'This field is required',
        minLength: min => value => (value && value.length >= min) || `At least ${min} characters required`,
        email: value => !value || /.+@.+\..+/.test(value) || 'Valid email format required',
        passwordMatch: value => value === this.form.password || 'Passwords must match'
      }
    };
  },
  methods: {
    async submitForm() {
      if (!this.$refs.form.validate()) {
        return;
      }
      
      this.loading = true;
      
      try {
        const response = await fetch('/auth/register', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(this.form)
        });
        
        const data = await response.json();
        
        if (data.status === 'success') {
          this.$emit('show-snackbar', 'Account created successfully! Please sign in.', 'success');
          setTimeout(() => {
            this.$emit('navigate', 'login');
          }, 2000);
        } else {
          this.$emit('show-snackbar', data.message || 'Registration failed', 'error');
        }
      } catch (error) {
        console.error('Registration error:', error);
        this.$emit('show-snackbar', 'An error occurred during registration', 'error');
      } finally {
        this.loading = false;
      }
    },

  }
};