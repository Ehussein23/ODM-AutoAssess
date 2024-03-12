const extractTestCases = require('./extractTestCases.js');
const { By } = require('selenium-webdriver');
const fs = require('fs');

// Dummy-Funktionen für die asynchronen Aufrufe, ersetzen Sie sie durch Ihre tatsächlichen Implementierungen
async function getAnswerFromCodeList(CodeList, answersText) {
    return "Answer from code list"; // Dummy-Antwort
}

async function fillInputElement(formOID, itemGroupContentOID, itemFieldOID, inputValue) {
    console.log("Filling input element"); // Dummy-Implementierung
}

async function getHtmlElementText(formOID, itemGroupContentOID, itemFieldOID) {
    return "HTML element text"; // Dummy-Text
}

async function checkVisibilityAndClick(driver, studyEventSelector, formSelector, itemGroupContentSelector, itemFieldSelector, conditionOID) {
    console.log("Checking visibility and clicking"); // Dummy-Implementierung
    return true; // Dummy-Rückgabewert
}

async function generateTests() {
    const testGenerator = new extractTestCases();
    const testCases = testGenerator.extractTestCasesFromHTML('./ODM_testCases_Screener_3.html');

    let testFileContent = '';

    // Definiere Tests basierend auf den Testfällen
    for (const testCase of testCases) {
        const testDescriptions = [];
        const testCaseID = testCase.testCaseID;
        const testCaseDescription = `Testcase: ${testCaseID}`;

        testDescriptions.push({ testCaseDescription: testCaseDescription});

        for (const testItem of testCase.testItems) {
            const { dataType, methodOID, answersText, questionText, CodeList } = testItem;
            
            //Selectors def
            const rootOIDParts = testItem.rootOID.split('-');
            const studyEventOID = rootOIDParts[0];
            const formOID = rootOIDParts[1];
            const itemGroupContentOID = rootOIDParts[2];
            const itemFieldOID = rootOIDParts[3];

            const StudyEventSelector = `#clinicaldata-study-event-panel-blocks a[oid="${studyEventOID}"]`;
            const FormSelector = `#clinicaldata-form-panel-blocks a[oid="${formOID}"]`;
            const ItemGroupContentSelector = `#clinicaldata-content .item-group-content[item-group-content-oid="${itemGroupContentOID}"]`;
            const ItemFieldSelector = `#clinicaldata-content .item-field[item-field-oid="${itemFieldOID}"]`;


            const isOutput = methodOID !== 'None';
            let command = ''; // Initialize command variable

            if (CodeList !== 'None') {
                command = await getAnswerFromCodeList(CodeList, answersText); // First async function
            } else {
                command = answersText; // No async function
                await fillInputElement(formOID, itemGroupContentOID, itemFieldOID, command); // Second async function
            }

            if (isOutput) {
                const htmlElementText = await getHtmlElementText(formOID, itemGroupContentOID, itemFieldOID); // Third async function
                if (htmlElementText === answersText) {
                    console.log(`Output: ${answersText} matches expected text for question: ${questionText}`);
                } else {
                    console.log(`Output: ${answersText} does not match expected text for question: ${questionText}`);
                }
            }

            const testItmeDescription = `Test für Item: ${questionText}`;
            const testFunction = async () => {
                const studyEventSelector = StudyEventSelector;
                const formSelector = FormSelector;
                const itemGroupContentSelector = ItemGroupContentSelector;
                const itemFieldSelector = ItemFieldSelector;

                const isVisible = await checkVisibilityAndClick(driver, studyEventSelector, formSelector, itemGroupContentSelector, itemFieldSelector, conditionOID);

                if (isVisible) {
                    const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));
                    // Fügen Sie hier den Befehl mit den await-Befehlen ein
                    // z.B. command += await someAsyncFunction();
                } else {
                    console.log(`Element nicht sichtbar: ${questionText}`);
                }
            };

            testDescriptions.push({ testItmeDescription: testItmeDescription, test: testFunction });
        }

        console.log(testDescriptions)
        
        // Keep track of unique testCaseDescriptions to ensure `describe` block is added only once per testCaseDescription

        testFileContent += `describe('${testDescriptions[0].testCaseDescription}', () => {\n\n`;
        testDescriptions.forEach((testDescription, index) => {
            // Add the individual test (`test()`) for each test testCaseDescription
            testFileContent += `    test('${testDescription.testItmeDescription}', `;
            testFileContent += `${testDescription.test});\n\n`;
        });

        // Close the `describe` block
        testFileContent += `});\n\n`;

    }

    // Erstelle die Testdatei basierend auf den Testbeschreibungen    

    fs.writeFileSync('Elyas_selenium_tests_generated.js', testFileContent);
}

generateTests().then(() => console.log('Tests erfolgreich generiert')).catch(err => console.error('Fehler beim Generieren der Tests:', err));
