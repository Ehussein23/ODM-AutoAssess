const { createChromeWebDriver } = require('./config/webdriver.js');

beforeAll(async () => {
  global.driver = createChromeWebDriver();
});

afterAll(async () => {
  //await global.driver.quit();
});
