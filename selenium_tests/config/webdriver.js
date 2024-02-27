const { Builder } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

// Pfad zum ChromeDriver angeben
const service = new chrome.ServiceBuilder('C:\Program Files (x86)\chromedriver-win64').build();
chrome.setDefaultService(service);

// Exportieren der Funktion zum Erstellen eines WebDriver für den Chrome-Browser
module.exports.createChromeDriver = function() {
    return new Builder().forBrowser('chrome').build();
};
