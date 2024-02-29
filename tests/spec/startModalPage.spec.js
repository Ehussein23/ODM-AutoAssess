const StartModalPage = require('../pageObjects/startModalPage');

describe('Start Modal Page Tests', () => {
    let startModalPage;

    beforeEach(async () => {
        startModalPage = new StartModalPage(global.driver);
    });

    afterEach(async () => {
        // Hier können Sie ggf. aufräumen oder Zusatzfunktionen ausführen
    });

    test('Check if start modal is open', async () => {
        // Neue Seite öffnen (falls erforderlich)
        await startModalPage.openPage();

        // Überprüfen, ob das Start-Modal geöffnet ist
        const modalClass = await startModalPage.getModalClass();
        expect(modalClass).toContain('modal is-active');
    });

    test('Click on new project button', async () => {

        // Auf die Schaltfläche "Neues Projekt" klicken
        await startModalPage.clickNewProjectButton();

        // Hier können Sie weitere Assertions oder Überprüfungen hinzufügen, ob das Testprojekt korrekt angeklickt wurde
    });

    // Weitere Tests...
});
