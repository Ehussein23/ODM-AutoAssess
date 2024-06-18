module.exports = {
  // Testumgebung für die Ausführung von Tests
  testEnvironment: 'allure-jest/node',
  
  testTimeout: 1000000,

  // Vor dem Starten von Jest auszuführende Setup-Dateien
  setupFilesAfterEnv: ['./jest.setup.js'],

   // Konfiguration für die Umgebungsvariablen
   testEnvironmentOptions: {
    url: "https://mdm.mi.uni-heidelberg.de/openedc/",
  },

  // Verwendung von beiden Reportern
  reporters: [
    'default',
    ['jest-allure', { outputDir: './allure-results' }]
  ],
};
