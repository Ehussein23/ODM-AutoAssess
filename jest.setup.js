const { createChromeWebDriver } = require('./config/webdriver.js');
global.driver = createChromeWebDriver();

beforeAll(async () => {
  //global.driver = createChromeWebDriver();
});

afterAll(async () => {
  //await global.driver.quit();
});
