const { Builder } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

const isWindows = process.platform === "win32";
const customChromePath = isWindows 
    ? "config/Chrome/chrome.exe" 
    : "/usr/bin/google-chrome";  // Linux Docker path

const chromeDriverPath = isWindows 
    ? "config/chromedriver/chromedriver.exe" 
    : "/usr/local/bin/chromedriver"; // Default for Linux

// Set system property for ChromeDriver executable path
process.env['webdriver.chrome.driver'] = chromeDriverPath;

module.exports.createChromeWebDriver = function() {
    // Set Chrome options to use the custom Chrome executable
    const options = new chrome.Options()
    .setChromeBinaryPath(customChromePath)
    .windowSize({ width: 1920, height: 1080 }) // Set the window size
    //.add_argument('--no-sandbox')
    //.add_argument('--disable-dev-shm-usage')
    .addArguments('--headless')

    const driver = new Builder()
        .forBrowser('chrome')
        .setChromeOptions(options)
        .build();
    
    return driver;
};

afterAll(async () => {
   // await global.driver.quit();
});


