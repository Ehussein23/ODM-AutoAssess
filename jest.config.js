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
};


/*process.env.PUPPETEER_WS_ENDPOINTS = "ws://localhost:3000";

module.exports = {
  // Test environment for running tests
  testEnvironment: 'jest-environment-puppeteer',

  // Jest configuration for using Puppeteer
  testEnvironmentOptions: {
    "seleniumArgs": ["--browser=chrome"],
    "url": "https://mdm.mi.uni-heidelberg.de/openedc/",
    "puppeteer": {
      "launch": {
        "args": ["--no-sandbox", "--disable-setuid-sandbox"],
        "headless": true
      }
    }
  },

  // List of file paths or patterns Jest should ignore
  testPathIgnorePatterns: [
    "/node_modules/"
  ]
};*/