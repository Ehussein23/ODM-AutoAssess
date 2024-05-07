module.exports = {
  // Testumgebung für die Ausführung von Tests
  testEnvironment: 'node',
  
  testTimeout: 1000000,

  // Vor dem Starten von Jest auszuführende Setup-Dateien
  setupFilesAfterEnv: ['./jest.setup.js'],

   // Konfiguration für die Umgebungsvariablen
   testEnvironmentOptions: {
    url: "https://mdm.mi.uni-heidelberg.de/openedc/",
  },

  reporters: [
    "default",
    ["jest-html-reporter", {
      pageTitle: "Test Report"
    }]
  ],
};
