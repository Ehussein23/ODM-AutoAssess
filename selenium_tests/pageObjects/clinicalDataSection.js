const { By, until } = require('selenium-webdriver');

class ClinicalDataSection {
    constructor(driver) {
        this.driver = driver;
        // IDs der einzelnen Spalten
        this.subjectsColumnId = "subjects-column";
        this.studyEventsColumnId = "clinicaldata-study-events-column";
        this.formsColumnId = "clinicaldata-forms-column";
        this.clinicalDataColumnId = "clinicaldata-column";

        // IDs der spezifischen Elemente in den Spalten
        this.SubjectInputElement = "subject-key-mode-manual-element";
        this.addSubjectInputId = "add-subject-input";
        this.nextButtonId = "clinicaldata-next-button";
        this.previousButtonId = "clinicaldata-previous-button";
        this.closeButtonId = "clinicaldata-close-button";
        this.languageSelectId = "form-language-select-container";
    }

    async isSubjectsColumnVisible() {
        //await this.driver.wait(until.elementIsVisible(By.id(this.subjectsColumnId)), 5000);
        const subjectsColumn = await this.driver.findElement(By.id(this.subjectsColumnId));
        return await subjectsColumn.isDisplayed();
    }

    async isStudyEventsColumnVisible() {
        const studyEventsColumn = await this.driver.findElement(By.id(this.studyEventsColumnId));
        return await studyEventsColumn.isDisplayed();
    }

    async isFormsColumnVisible() {
        const formsColumn = await this.driver.findElement(By.id(this.formsColumnId));
        return await formsColumn.isDisplayed();
    }

    async isClinicalDataColumnVisible() {
        const clinicalDataColumn = await this.driver.findElement(By.id(this.clinicalDataColumnId));
        return await clinicalDataColumn.isDisplayed();
    }

    async enterSubjectInSubjectsColumn(subject) {
       // await this.driver.wait(until.elementIsVisible(By.id(this.addSubjectInputId)), 5000);
       const subjectInputElement = await this.driver.findElement(By.id(this.SubjectInputElement));
        const addSubjectInput = await subjectInputElement.findElement(By.id(this.addSubjectInputId));
        await addSubjectInput.sendKeys(subject);

        await new Promise(resolve => setTimeout(resolve, 1000));

        const addButton = await this.driver.findElement(By.xpath("//button[contains(@onclick, 'addSubjectManual') and contains(@i18n, 'add')]"));
        await addButton.click();
    }

    async clickNextButtonInClinicalDataColumn() {
        const nextButton = await this.driver.findElement(By.id(this.nextButtonId));
        await nextButton.click();
    }

    async clickPreviousButtonInClinicalDataColumn() {
        const previousButton = await this.driver.findElement(By.id(this.previousButtonId));
        await previousButton.click();
    }

    async clickCloseButtonInClinicalDataColumn() {
        const closeButton = await this.driver.findElement(By.id(this.closeButtonId));
        await closeButton.click();
    }

    async selectGermanLanguage() {
        const languageSelectElement = await this.driver.findElement(By.id(this.languageSelectId));
        const selectElement = await languageSelectElement.findElement(By.id("language-select-inner"));
        //await SelectElement.sendKeys('de'); // 'de' is the value of the German option

        const optionElements = await selectElement.findElements(By.css('option'));

        // Iterate over each option element to find the one with the desired value
        for (const optionElement of optionElements) {
            const optionValue = await optionElement.getAttribute('value');
            const optionText = await optionElement.getText();

            // If the option value matches the desired value, select it and break the loop
            //if (optionText === 'Deutsch' || optionText === 'German') {
            if (optionText === 'Englisch' || optionText === 'english') {
                await selectElement.click();
                await selectElement.sendKeys(optionValue);
            }
        }

        // Click the dropdown to open it
        await selectElement.click();
    }

}

module.exports = ClinicalDataSection;
