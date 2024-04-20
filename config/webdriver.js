const { Builder } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

// Path to the custom Chrome executable
const customChromePath = 'config/chrome/chrome.exe'; 

// Path to the ChromeDriver executable
const chromeDriverPath = 'config/chromeDriver/chromedriver.exe';

// Set system property for ChromeDriver executable path
process.env['webdriver.chrome.driver'] = chromeDriverPath;

module.exports.createChromeWebDriver = function() {
    // Set Chrome options to use the custom Chrome executable
    const options = new chrome.Options()
    .setChromeBinaryPath(customChromePath)
    .windowSize({ width: 1920, height: 1080 }); // Aktivieren Sie den Headless-Modus und setzen Sie die Fenstergröße

    const driver = new Builder()
        .forBrowser('chrome')
        .setChromeOptions(options)
        .build();
    
    return driver;
};

afterAll(async () => {
   // await global.driver.quit();
});


