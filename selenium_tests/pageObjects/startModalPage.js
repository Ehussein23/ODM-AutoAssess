/*
const { By, until } = require('selenium-webdriver');

class StartModalPage {
    constructor(driver) {
        this.driver = driver;
        this.startModalId = 'start-modal';
        this.newProjectButtonId = 'new-project-button';
        this.openButtonId = 'open-button';
        this.importMDMButtonId = 'import-mdm-button';
        this.exampleButtonId = 'example-button';
        //this.startModal = this.driver.findElement(By.css('#start-modal'));
    }

    async openPage() {
        const url = "https://mdm.mi.uni-heidelberg.de/openedc/"; // Holen Sie sich die URL aus den Umgebungsvariablen
        if (!url) {
            throw new Error('URL is not defined');
        }
    
        await this.driver.get(url);
        // Hier können Sie zusätzliche Initialisierungslogik hinzufügen, falls erforderlich
    } 

    async isOpen() {
        await this.driver.wait(until.elementLocated(By.id(this.startModalId)));
        const startModal = await this.driver.findElement(By.id(this.startModalId));
        return await startModal.isDisplayed();
    }

    async getModalClass() {
        const startModal = await this.driver.findElement(By.id('start-modal'));
        return await startModal.getAttribute('class');
    }

    async clickNewProjectButton() {
        await this.driver.wait(until.elementLocated(By.id(this.newProjectButtonId)));
        const newProjectButton = await this.driver.findElement(By.id(this.newProjectButtonId));
        await newProjectButton.click();
    }

    async clickOpenButton() {
        await this.driver.wait(until.elementLocated(By.id(this.openButtonId)));
        const openButton = await this.driver.findElement(By.id(this.openButtonId));
        await openButton.click();
    }

    async clickImportMDMButton() {
        await this.driver.wait(until.elementLocated(By.id(this.importMDMButtonId)));
        const importMDMButton = await this.driver.findElement(By.id(this.importMDMButtonId));
        await importMDMButton.click();
    }

    async clickExampleButton() {
        await this.driver.wait(until.elementLocated(By.id(this.exampleButtonId)));
        const exampleButton = await this.driver.findElement(By.id(this.exampleButtonId));
        await exampleButton.click();
    }

    // Weitere Methoden hier...
}

module.exports = StartModalPage;
*/


const { By, until } = require('selenium-webdriver');
class StartModalPage {
    constructor(driver) {
        this.driver = driver;
        // IDs
        this.startModalId = "start-modal";
        this.openButtonId = "open-odm-button";

        // Xpath
        this.startModalXPath = `//*[@id='${this.startModalId}']`;
        this.buttonsContainerXPath = `${this.startModalXPath}//div[@class='columns is-centered is-multiline']`;
        this.newProjectButtonXPath = `${this.buttonsContainerXPath}//button[contains(text(), 'New Project')]`;
        this.openButtonXPath = `${this.buttonsContainerXPath}//button[contains(text(), 'Open')]`;
        this.importMDMButtonXPath = `${this.buttonsContainerXPath}//button[contains(text(), 'Import MDM-Portal')]`;
        this.exampleButtonXPath = `${this.buttonsContainerXPath}//button[contains(text(), 'Example')]`;

    }

    /**
     * @see test
     */    
    async openPage() {
        const url = "https://mdm.mi.uni-heidelberg.de/openedc/";
        await this.driver.get(url);
        
        // Warten, bis das Startmodal-Element vorhanden ist
        await this.driver.wait(until.elementLocated(By.xpath(this.startModalXPath)));    
    }

    async isOpen() {
        await this.driver.wait(until.elementLocated(By.xpath(this.startModalXPath)));
        const startModal = await this.driver.findElement(By.xpath(this.startModalXPath));
        return await startModal.isDisplayed();
    }

    async clickNewProjectButton() {
        //await this.driver.wait(until.elementLocated(By.xpath(this.newProjectButtonXPath)));
        const newProjectButton = await this.driver.findElement(By.xpath(this.newProjectButtonXPath));
        await newProjectButton.click();
    }

    async clickOpenButton() {
        //await this.driver.wait(until.elementLocated(By.xpath(this.openButtonXPath)));
        const openButton = await this.driver.findElement(By.id(this.openButtonId));
        await openButton.click();
    }

    async setODMFilePath(filePath) {
        const fileInputElement = await this.driver.findElement(By.name('odm-xml'));
        // Datei auswählen, indem der Dateipfad an das Datei-Upload-Popup gesendet wird
        await fileInputElement.sendKeys(filePath);
        await new Promise(resolve => setTimeout(resolve, 1000));
    
        // Warten, bis das Datei-Upload-Popup geschlossen ist und der ausgewählte Dateipfad sichtbar wird
        //await this.driver.wait(until.elementTextMatches(fileInputElement, new RegExp(filePath)), 5000);
    }    

    async clickImportMDMButton() {
        //await this.driver.wait(until.elementLocated(By.xpath(this.importMDMButtonXPath)));
        const importMDMButton = await this.driver.findElement(By.xpath(this.importMDMButtonXPath));
        await importMDMButton.click();
    }

    async clickExampleButton() {
        //await this.driver.wait(until.elementLocated(By.xpath(this.exampleButtonXPath)));
        const exampleButton = await this.driver.findElement(By.xpath(this.exampleButtonXPath));
        await exampleButton.click();
    }
}

module.exports = StartModalPage;
