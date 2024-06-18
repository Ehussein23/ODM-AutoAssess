const StartModalPage = require('../pageObjects/startModalPage');
const NavBarMenu = require('../pageObjects/navBarMenu');
const  generateTests = require('../ODM/generateTestsFile');

// Start IMI-EDC and load the ODM-File
describe('Start Modal Page controls', () => {
    let startModalPage;
    
    const path = require('path');
    //const filePath = path.resolve(__dirname, 'utils', 'ScreenerPsychosomatischesKonsil_metadata_Version2.xml');
    const filePath = path.join(__dirname, '..', '..', 'web_Front_end', 'generated_files', 'uploaded_ODM_file.xml');


    beforeAll(async () => {
        startModalPage = new StartModalPage(global.driver);
        await startModalPage.openPage(); // Öffnen der Seite vor allen Tests
        await new Promise(resolve => setTimeout(resolve, 3000)); // Warten für 5 Sekunden
        await driver.manage().window().maximize();
        await driver.executeScript("document.body.style.zoom = 'scale(0.7)'");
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
        await new Promise(resolve => setTimeout(resolve, 2000)); // Warten für 5 Sekunden
    });

    beforeEach(async () => {
        //clinicalDataSection = new ClinicalDataSection(global.driver);
    });

    test('Change language to German', async () => {
        await navBarMenu.changeLanguageToGerman();
    });

    test('Get IMI-EDC Version', async () => {
        const version = await navBarMenu.getVersionFromAboutModal();
        console.log(version);
    });
});


generateTests(global.driver);
//interactWithMessageModal(global.driver);