const { Builder } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

module.exports.createChromeWebDriver = function() {
    const options = new chrome.Options().windowSize({ width: 1920, height: 1080 }); // Aktivieren Sie den Headless-Modus und setzen Sie die Fenstergröße
    const driver = new Builder()
        .forBrowser('chrome')
        .setChromeOptions(options)
        .build();
    
    return driver;
};

afterAll(async () => {
   // await global.driver.quit();
});

/* Proxy-Konfiguration und benutzerdefinierte Browserkonfiguration
const options = new chrome.Options()
    .setProxy({ proxyType: 'manual', httpProxy: 'your_http_proxy', sslProxy: 'your_ssl_proxy' }) // Proxy-Konfiguration hinzufügen
    .windowSize({ width: 1920, height: 1080 });

// Wartezeiten konfigurieren
const driver = new Builder()
    .forBrowser('chrome')
    .setChromeOptions(options)
    .setPageLoadTimeout(30000) // Timeout für das Laden der Seite festlegen
    .setScriptTimeout(10000) // Timeout für die Ausführung von JavaScript festlegen
    .build();

// Weitere Testschritte hier...*/
