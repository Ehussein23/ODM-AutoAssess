// Importieren der Funktion zum Erstellen des Chrome-Drivers
const { createChromeDriver } = require('../config/webdriver');

// Importieren des Page Objects für die Startmodal-Seite
const StartModalPage = require('../pageObjects/startModalPage');

// Testfall für die Startmodal-Seite
describe('Startmodal-Seite Tests', () => {
    // Vor jedem Testfall: WebDriver erstellen
    let driver;
    beforeEach(() => {
        driver = createChromeDriver();
    });

    // Nach jedem Testfall: WebDriver beenden
    afterEach(async () => {
        await driver.quit();
    });

    // Testfall: Überprüfen der Startseite
    test('Überprüfen der Startseite', async () => {
        // Page Object für die Startmodal-Seite initialisieren
        const startModalPage = new StartModalPage(driver);

        // Testschritte hier...
    });

    // Weitere Testfälle...
});
