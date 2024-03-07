const { By } = require('selenium-webdriver');
const cheerio = require('cheerio');
const fs = require('fs');

class extractTestCases {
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
        //this.generateSeleniumTests(testCases);
    }


}

module.exports = extractTestCases;

/*class SeleniumTestGenerator {
    // Andere Methoden...
 
    generateSeleniumTests(testCases) {
        for (const testCase of testCases) {
            for (const testItem of testCase.testItems) {
                const { dataType, methodOID, answersText, questionText, CodeList } = testItem;
                const rootOIDParts = testItem.rootOID.split('-');
                const studyEventOID = rootOIDParts[0];
                const formOID = rootOIDParts[1];
                const itemGroupContentOID = rootOIDParts[2];
                const itemFieldOID = rootOIDParts[3];
            
                // selektoren 
                const studyEventSelector = `#clinicaldata-study-event-panel-blocks a[oid="${studyEventOID}"]`;
                const formSelector = `#clinicaldata-form-panel-blocks a[oid="${formOID}"]`;
                const itemGroupContentSelector = `#clinicaldata-content .item-group-content[item-group-content-oid="${itemGroupContentOID}"]`;
                const itemFieldSelector = `#clinicaldata-content .item-field[item-field-oid="${itemFieldOID}"]`;



                const isOutput = methodOID !== 'None';

                let inputValue;
                if (CodeList !== 'None') {
                    // Wenn eine CodeList vorhanden ist, wählen Sie eine Antwort aus, die mit answersText übereinstimmt
                    inputValue = this.getAnswerFromCodeList(CodeList, answersText);
                } else {
                    inputValue = answersText; // Bei anderen Datentypen wird der Wert aus answersText genommen
                    this.fillInputElement(formOID, itemGroupContentOID, itemFieldOID, inputValue);
                }

                if (isOutput) {
                    // Hier wird der Text im HTML-Element abgerufen und mit dem answersText verglichen
                    const htmlElementText = this.getHtmlElementText(formOID, itemGroupContentOID, itemFieldOID);
                    if (htmlElementText === answersText) {
                        console.log(`Output: ${answersText} matches expected text for question: ${questionText}`);
                    } else {
                        console.log(`Output: ${answersText} does not match expected text for question: ${questionText}`);
                    }
                }                
            
                // Hier kannst du die Selektoren weiterverarbeiten oder speichern, wie du möchtest
                console.log(`Study Event Selector: ${studyEventSelector}`);
                console.log(`Form Selector: ${formSelector}`);
                console.log(`Item Group Content Selector: ${itemGroupContentSelector}`);
                console.log(`Item Field Selector: ${itemFieldSelector}`);
            }
        }  
    }

    getHtmlElementText(formOID, itemGroupContentOID, itemFieldOID) {
        // Hier den Text des HTML-Elements abrufen und zurückgeben
    }

    getAnswerFromCodeList(codeList, expectedAnswer) {
        // Implementieren Sie hier die Logik, um die Antwort aus der CodeList zu wählen, die mit expectedAnswer übereinstimmt
    }
}
*/



