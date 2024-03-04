const StartModalPage = require('../pageObjects/startModalPage');
const ClinicalDataSection = require('../pageObjects/clinicalDataSection');

describe('Start Modal Page Tests', () => {
    let startModalPage;
    let clinicalDataSection;
    const filePath = "C:/Users/elyas/OneDrive - Universität Heidelberg/Elyas_Phd/Doku/ODM/ODM_ZMP/Psychosomatik/Screener Psychosomatisches Konsil_metadata_Version2.xml";

    beforeAll(async () => {
        startModalPage = new StartModalPage(global.driver);
        await startModalPage.openPage(); // Öffnen der Seite vor allen Tests
        await new Promise(resolve => setTimeout(resolve, 5000)); // Warten für 5 Sekunden
    });

    beforeEach(async () => {
        clinicalDataSection = new ClinicalDataSection(global.driver);
    });

    test('Check if start modal is open', async () => {
        const startModal = await startModalPage.isOpen();
        expect(startModal).toBe(true);
    });

    test('Click on open button', async () => {
        await startModalPage.setODMFilePath(filePath);
        //await startModalPage.clickOpenButton();
    });

    test('Add test person to subjects column if visible', async () => {
        const isSubjectsColumnVisible = await clinicalDataSection.isSubjectsColumnVisible();
        expect(isSubjectsColumnVisible).toBe(true);
        
        if (isSubjectsColumnVisible) {
            await clinicalDataSection.enterSubjectInSubjectsColumn('Testperson 1');
        }
    });
});
