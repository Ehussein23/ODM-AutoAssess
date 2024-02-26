// Importieren des Page Objects
const StartModalPage = require('../pageObjects/startModalPage');

describe('Startmodal Page Tests', () => {
    let startModalPage;

    // Vor jedem Testfall wird eine neue Instanz des Page Objects erstellt
    beforeEach(() => {
        startModalPage = new StartModalPage();
    });

    // Testfall: Überprüfen, ob das Startmodal angezeigt wird
    it('Should display the start modal', async () => {
        await startModalPage.open(); // Öffnen des Startmodals (Beispiel)

        // Überprüfen, ob das Modal angezeigt wird
        expect(await startModalPage.isModalDisplayed()).toBe(true);
    });

    // Weitere Testfälle hier hinzufügen...
});
