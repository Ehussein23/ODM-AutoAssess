const { By, until } = require('selenium-webdriver');

class StartModalPage {
    constructor(driver) {
        this.driver = driver;
        this.startModalId = 'start-modal';
        this.newProjectButtonId = 'new-project-button';
        this.openButtonId = 'open-button';
        this.importMDMButtonId = 'import-mdm-button';
        this.exampleButtonId = 'example-button';
        this.startModal = this.driver.findElement(By.css('#start-modal'));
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
