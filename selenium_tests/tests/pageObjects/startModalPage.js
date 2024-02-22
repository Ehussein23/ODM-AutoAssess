// project/tests/pageObjects/startModalPage.js

class StartModalPage {
    constructor() {
      this.startModal = element(by.id('start-modal'));
      this.newProjectButton = element(by.id('new-project-button'));
      this.openButton = element(by.id('open-button'));
      this.importMDMButton = element(by.id('import-mdm-button'));
      this.exampleButton = element(by.id('example-button'));
    }
  
    async isOpen() {
      return await this.startModal.isPresent();
    }
  
    async clickNewProjectButton() {
      await this.newProjectButton.click();
    }
  
    async clickOpenButton() {
      await this.openButton.click();
    }
  
    async clickImportMDMButton() {
      await this.importMDMButton.click();
    }
  
    async clickExampleButton() {
      await this.exampleButton.click();
    }
  }
  
  module.exports = new StartModalPage();  