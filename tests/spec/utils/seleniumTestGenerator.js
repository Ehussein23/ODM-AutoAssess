/*
const fs = require('fs');
const { JSDOM } = require('jsdom');

class SeleniumTestGenerator {
    constructor(htmlFilePath) {
        this.htmlFilePath = htmlFilePath;
    }

    async generateTests() {
        const testCases = await this.readTestCasesFromHTML();
        if (!testCases || testCases.length === 0) {
            console.error('No test cases found in the HTML file.');
            return;
        }

        for (const testCase of testCases) {
            await this.generateSeleniumTest(testCase);
        }
    }

    async readTestCasesFromHTML() {
        const testCases = [];
        const htmlContent = fs.readFileSync(this.htmlFilePath, 'utf8');
        const dom = new JSDOM(htmlContent);
        const table = dom.window.document.querySelector('table');

        if (!table) {
            console.error('No table found in the HTML file.');
            return testCases;
        }

        const rows = table.querySelectorAll('tr');
        for (let i = 1; i < rows.length; i++) { // Start from index 1 to skip header row
            const columns = rows[i].querySelectorAll('td');
            const testCase = {
                itemRootOID: columns[0].textContent.trim(),
                questionText: columns[1].textContent.trim(),
                answersText: columns[2].textContent.trim(),
                dataType: columns[3].textContent.trim(),
                codedValue: columns[4].textContent.trim(),
                methodOID: columns[5].textContent.trim(),
                conditionOID: columns[6].textContent.trim()
            };
            testCases.push(testCase);
        }

        return testCases;
    }

    async generateSeleniumTest_p(testCase) {
        // Hier generieren Sie den Selenium-Test basierend auf den Testfallinformationen
        console.log('Generating Selenium test for test case:', testCase);
        // Implementieren Sie hier die Logik zum Generieren des Selenium-Tests
    }

    async generateSeleniumTest(testCase) {
        await this.driver.get('YOUR_URL_HERE'); // Ersetzen Sie 'YOUR_URL_HERE' durch die URL Ihrer Webseite
        await this.driver.wait(until.elementLocated(By.id('root_oid')), 10000);
    
        // Generieren Sie Ihre Selenium-Testschritte basierend auf dem Testfall
        if (testCase.data_type === 'text' || testCase.data_type === 'integer') {
            let inputElement = await this.driver.findElement(By.id(testCase.root_oid));
            await inputElement.sendKeys(testCase.question_text);
        } else if (testCase.data_type === 'boolean') {
            let checkboxElement = await this.driver.findElement(By.id(testCase.root_oid));
            if (testCase.answers_text === 'True') {
                await checkboxElement.click();
            }
        } else if (testCase.data_type === 'dropdown') {
            let dropdownElement = await this.driver.findElement(By.id(testCase.root_oid));
            await dropdownElement.click();
            let optionElement = await dropdownElement.findElement(By.xpath(`//option[text()='${testCase.answers_text}']`));
            await optionElement.click();
        } else if (testCase.data_type === 'checkbox') {
            let checkboxElement = await this.driver.findElement(By.id(testCase.root_oid));
            if (testCase.answers_text === 'True') {
                await checkboxElement.click();
            }
        }
        // Fügen Sie weitere Logik für andere Datenarten hinzu
    }
    
}

// Beispielverwendung:
const generator = new SeleniumTestGenerator('testCases.html');
generator.generateTests();
*/

const cheerio = require('cheerio');
const fs = require('fs');

class SeleniumTestGenerator {
    constructor() {}

    extractTestCasesFromHTML(htmlFilePath) {
        const html = fs.readFileSync(htmlFilePath, 'utf8');
        const $ = cheerio.load(html);
    
        const testCases = [];
    
        $('table').each((index, table) => {
            const previousTitle = $(table).prevAll('.table-title').first();
            const testCase = {
                testCaseID: previousTitle.text().trim(),
                testItems: []
            };

            $(table).find('tr').each((index, row) => {
                const columns = $(row).find('td');

                // Überprüfen Sie, ob mindestens ein Datenfeld in der Zeile vorhanden ist
                if (columns.length > 0) {
    
                    const testItem = {
                        counter: $(columns[0]).text(),
                        rootOID: $(columns[1]).text(),
                        questionText: $(columns[2]).text(),
                        answersText: $(columns[3]).text(),
                        dataType: $(columns[4]).text(),
                        codedValue: $(columns[5]).text(),
                        CodeList: $(columns[6]).text(),
                        methodOID: $(columns[7]).text(),
                        conditionOID: $(columns[8]).text()
                    };
        
                    testCase.testItems.push(testItem);
                }
            });
    
            testCases.push(testCase);
        });
    
        return testCases;
    }
    
}

module.exports = SeleniumTestGenerator;
