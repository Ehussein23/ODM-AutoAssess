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


