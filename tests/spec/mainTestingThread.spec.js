const StartModalPage = require('../pageObjects/startModalPage');
const NavBarMenu = require('../pageObjects/navBarMenu');
const  generateTests = require('./utils/generateTestsFile'); 

// Start IMI-EDC and load the ODM-File
describe('Start Modal Page controls', () => {
    let startModalPage;
    
    const path = require('path');
    //const filePath = path.resolve(__dirname, 'utils', 'ScreenerPsychosomatischesKonsil_metadata_Version2.xml');
    const filePath = path.resolve(__dirname, 'utils', 'WHO-5_metadata__2_.xml');


    beforeAll(async () => {
        startModalPage = new StartModalPage(global.driver);
        await startModalPage.openPage(); // Öffnen der Seite vor allen Tests
        await new Promise(resolve => setTimeout(resolve, 5000)); // Warten für 5 Sekunden
    });

    test('Check if start modal is open', async () => {
        const startModal = await startModalPage.isOpen();
        expect(startModal).toBe(true);
    });

    test('Click on open button', async () => {
        await startModalPage.setODMFilePath(filePath);
        //await startModalPage.clickOpenButton();
    });

    /*test('Add test person to subjects column if visible', async () => {
        const isSubjectsColumnVisible = await clinicalDataSection.isSubjectsColumnVisible();
        expect(isSubjectsColumnVisible).toBe(true);
        
        if (isSubjectsColumnVisible) {
            await clinicalDataSection.enterSubjectInSubjectsColumn('Testperson 1');
        }
    });*/
});

// Navigation bar menu items 
describe('Navigation bar menu controls', () => {
    
    let navBarMenu;
   
    beforeAll(async () => {
        navBarMenu = new NavBarMenu(global.driver);
        await new Promise(resolve => setTimeout(resolve, 5000)); // Warten für 5 Sekunden
    });

    beforeEach(async () => {
        //clinicalDataSection = new ClinicalDataSection(global.driver);
    });

    test('Change language to German', async () => {
         await navBarMenu.changeLanguageToGerman();
        //expect(startModal).toBe(true);
    });

    test('Get IMI-EDC Version', async () => {
        const version = await navBarMenu.getVersionFromAboutModal();
        console.log(version);
    });
});


generateTests(global.driver);