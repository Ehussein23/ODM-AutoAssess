export default {
  name: 'StatisticsCards',
  template: `
    <v-row>
      <v-col cols="12" sm="6" md="3" v-for="stat in statisticsData" :key="stat.key">
        <v-card 
          class="stat-card" 
          outlined 
          :class="{ 'stat-card-clickable': stat.navigable }"
          @click="handleStatCardClick(stat)"
        >
          <v-card-text>
            <div class="stat-icon" :class="stat.colorClass">
              <v-icon :color="stat.color" x-large>{{ stat.icon }}</v-icon>
            </div>
            <div class="stat-value" :class="stat.colorClass">{{ stat.value }}</div>
            <div class="stat-label">{{ stat.label }}</div>
            <div v-if="stat.navigable" class="stat-navigate-hint">
              <v-icon small color="grey">mdi-cursor-pointer</v-icon>
              <span class="caption grey--text">Click to view details</span>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  `,
  props: {
    stats: {
      type: Object,
      default: () => ({})
    }
  },
  computed: {
    statisticsData() {
      if (!this.stats) return [];
      
      return [
        {
          key: 'forms',
          icon: 'mdi-form-select',
          value: this.stats.forms || 0,
          label: 'Forms',
          color: 'primary',
          colorClass: 'primary--text',
          navigable: true,
          metadataPanel: 'forms'
        },
        {
          key: 'itemGroups',
          icon: 'mdi-format-list-group',
          value: this.stats.itemGroups || 0,
          label: 'Item Groups',
          color: 'primary',
          colorClass: 'primary--text',
          navigable: true,
          metadataPanel: 'itemGroups'
        },
        {
          key: 'items',
          icon: 'mdi-help-circle-outline',
          value: this.stats.items || 0,
          label: 'Questions (Items)',
          color: 'indigo',
          colorClass: 'indigo--text',
          navigable: true,
          metadataPanel: 'items'
        },
        {
          key: 'languages',
          icon: 'mdi-translate',
          value: this.stats.languages || 0,
          label: 'Languages',
          color: 'teal',
          colorClass: 'teal--text',
          navigable: false // No specific panel for languages
        },
        {
          key: 'codeLists',
          icon: 'mdi-menu',
          value: this.stats.codeLists || 0,
          label: 'Code Lists',
          color: 'orange',
          colorClass: 'orange--text',
          navigable: true,
          metadataPanel: 'codeLists'
        },
        {
          key: 'codeListItems',
          icon: 'mdi-message-question-outline',
          value: this.stats.codeListItems || 0,
          label: 'Code List Items',
          color: 'brown',
          colorClass: 'brown--text',
          navigable: true,
          metadataPanel: 'codeLists' // Same panel as code lists
        },
        {
          key: 'conditions',
          icon: 'mdi-not-equal-variant',
          value: this.stats.conditions || 0,
          label: 'Conditions',
          color: 'red',
          colorClass: 'red--text',
          navigable: true,
          metadataPanel: 'conditions'
        },
        {
          key: 'methods',
          icon: 'mdi-calculator',
          value: this.stats.methods || 0,
          label: 'Methods/Calculations',
          color: 'green',
          colorClass: 'green--text',
          navigable: true,
          metadataPanel: 'methods'
        }
      ];
    }
  },
  methods: {
    handleStatCardClick(stat) {
      if (!stat.navigable) return;
      
      console.log('StatisticsCard clicked:', stat.key, 'navigating to panel:', stat.metadataPanel);
      
      // Navigate to metadata page and specific panel
      this.$emit('navigate-to-metadata', {
        panel: stat.metadataPanel,
        key: stat.key
      });
    }
  }
}
