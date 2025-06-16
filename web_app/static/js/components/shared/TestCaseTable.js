export default {
  name: 'TestCaseTable',
  template: `
    <v-expansion-panels>
      <v-expansion-panel v-for="testCase in testCases" :key="testCase.test_case_id">
        <v-expansion-panel-header>
          <div class="d-flex align-center">
            <v-icon left :color="isRecalculated ? 'warning' : 'primary'">
              {{ isRecalculated ? 'mdi-calculator' : 'mdi-clipboard-text' }}
            </v-icon>
            <span class="text-h6">
              {{ isRecalculated ? 'Recalculated ' : '' }}Test Case {{ testCase.test_case_id }}
            </span>
          </div>
        </v-expansion-panel-header>
        <v-expansion-panel-content>
          <v-data-table
            :headers="tableHeaders"
            :items="getItemsWithTestCaseId(testCase)"
            class="elevation-1"
            :items-per-page="50"
            dense
          >
            <!-- Custom formatter für die ConditionOID-Spalte -->
            <template v-slot:item.ConditionOID="{ item }">
              <v-chip 
                v-if="item.ConditionOID && item.ConditionOID !== '-'" 
                small 
                color="warning" 
                text-color="white"
              >
                {{ item.ConditionOID }}
              </v-chip>
              <span v-else>'None'</span>
            </template>
            
            <!-- Custom formatter für die MethodOID-Spalte -->
            <template v-slot:item.MethodOID="{ item }">
              <v-chip 
                v-if="item.MethodOID && item.MethodOID !== '-'" 
                small 
                color="primary" 
                text-color="white"
              >
                {{ item.MethodOID }}
              </v-chip>
              <span v-else>'None'</span>
            </template>
            
            <!-- Custom formatter für die CodeList-Spalte -->
            <template v-slot:item.CodeList="{ item }">
              <span>{{ item.CodeList || 'None' }}</span>
            </template>
            
            <!-- Custom formatter für die GroupConditionOID-Spalte -->
            <template v-slot:item.GroupConditionOID="{ item }">
              <span>{{ (item.GroupConditionOID && item.GroupConditionOID !== '-') ? item.GroupConditionOID : 'None' }}</span>
            </template>
            
            <!-- Custom formatter für die FormConditionOID-Spalte -->
            <template v-slot:item.FormConditionOID="{ item }">
              <span>{{ (item.FormConditionOID && item.FormConditionOID !== '-') ? item.FormConditionOID : 'None' }}</span>
            </template>
            
            <!-- VERBESSERTE Aktionen-Spalte -->
            <template v-slot:item.actions="{ item }" v-if="!isRecalculated">
              <v-btn 
                small 
                icon 
                color="primary" 
                @click="handleDetailsClick(item)"
                :disabled="detailsButtonDisabled"
                :loading="detailsButtonLoading"
              >
                <v-icon small>mdi-information-outline</v-icon>
              </v-btn>
            </template>
          </v-data-table>
        </v-expansion-panel-content>
      </v-expansion-panel>
    </v-expansion-panels>
  `,
  props: {
    testCases: {
      type: Array,
      default: () => []
    },
    isRecalculated: {
      type: Boolean,
      default: false
    }
  },
  computed: {
    tableHeaders() {
      const baseHeaders = [
        { text: 'Item Root OID', value: 'FormalExpressionOID', width: '150px' },
        { text: 'Question Text', value: 'QuestionText', width: '20%' },
        { text: 'Answers Text', value: 'Answers-Text', width: '15%' },
        { text: 'Data Type', value: 'DataType', width: '100px' },
        { text: 'Coded Value', value: 'CodedValue', width: '110px' },
        { text: 'Code List', value: 'CodeList', width: '100px' },
        { text: 'Method OID', value: 'MethodOID', width: '120px' },
        { text: 'Item Condition OID', value: 'ConditionOID', width: '150px' },
        { text: 'Group Condition OID', value: 'GroupConditionOID', width: '150px' },
        { text: 'Form Condition OID', value: 'FormConditionOID', width: '150px' }
      ];
      
      // Füge Details-Spalte nur bei Original Test Cases hinzu
      if (!this.isRecalculated) {
        baseHeaders.push({ text: 'Details', value: 'actions', sortable: false, width: '80px' });
      }
      
      return baseHeaders;
    }
  },
  data() {
    return {
      detailsButtonDisabled: false,
      detailsButtonLoading: false,
      clickTimeout: null
    }
  },
  methods: {
    getItemsWithTestCaseId(testCase) {
      // Ensure each item has the test_case_id
      return testCase.items.map(item => ({
        ...item,
        test_case_id: testCase.test_case_id
      }));
    },
    
    handleDetailsClick(item) {
      console.log('Details-Button geklickt für Item:', item.ItemOID);
      
      // Verhindere mehrfache Klicks
      if (this.detailsButtonDisabled || this.detailsButtonLoading) {
        console.log('Button ist deaktiviert, überspringe...');
        return;
      }
      
      // Button-State setzen
      this.detailsButtonDisabled = true;
      this.detailsButtonLoading = true;
      
      // Timeout für vorherigen Klick löschen
      if (this.clickTimeout) {
        clearTimeout(this.clickTimeout);
      }
      
      // Event mit Verzögerung emittieren
      this.clickTimeout = setTimeout(() => {
        console.log('Emittiere show-item-details Event');
        this.$emit('show-item-details', item);
        
        // Button nach kurzer Zeit wieder aktivieren
        setTimeout(() => {
          this.detailsButtonDisabled = false;
          this.detailsButtonLoading = false;
        }, 1000);
      }, 100);
    }
  },
  
  // Cleanup bei Komponenten-Zerstörung
  beforeDestroy() {
    if (this.clickTimeout) {
      clearTimeout(this.clickTimeout);
    }
  }
}
