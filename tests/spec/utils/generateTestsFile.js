const extractTestCases = require('./extractTestCases.js');
const { By } = require('selenium-webdriver');
const fs = require('fs');

let previousForm; // Globale Variable für das aktuelle Formular

async function ensureVisible(element) {
    const classAttributeValue = await element.getAttribute('class');
    const isActive = classAttributeValue.includes('is-active');
    if (!isActive) {

        await element.click();
        //await driver.sleep(1000);
    }
}

async function checkVisibilityAndClick( driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID) {
    try {
        const studyEventElement = await driver.findElement(By.css(studyEventSelector));
        await ensureVisible(studyEventElement);
        
        // Formular wird nur beim ersten Aufruf dieser Funktion aktualisiert
        const formElement = await driver.findElement(By.css(formSelector));
        if (previousForm !== undefined && formElement !== previousForm){
            await monitorFormChanges(formElement);
        }

        await ensureVisible(formElement);
        
        //const itemGroupContentElement = await driver.findElement(By.css(itemGroupContentSelector));
        const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

        //await itemFieldElement.click();

        // Überprüfen, ob das Item sichtbar ist
        //const isVisible = await itemFieldElement.isDisplayed();

        // Überprüfen, ob die Condition erfüllt ist
        const isConditionMet = conditionOID === 'None' || conditionOID.includes('Condition is met');

        // Falls das Item nicht sichtbar ist und die Condition erfüllt ist, durch Klicken auf Study-Event und Form sichtbar machen
        if (itemFieldElement && isConditionMet) {
            //console.log('Item is now visible after clicking Study-Event and Form.');
            return true;
        } else {
            //console.log('Item is not visible or condition is not met.');
            return false;
        }
    } catch (error) {
        console.error('Error:', error.message);
    }
}

async function selectAnswer( itemFieldSelector, testItem) {
    const { rootOID, questionText, answersText, codedValue } = testItem;

    const itemFieldOID = rootOID.split('-')[3];

    // Finden des Elternelements
    const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

    // Finden des Frageelements innerhalb des Elternelements
    const questionTextSelector = '.item-question label';
    const questionElement = await itemFieldElement.findElement(By.css(questionTextSelector));

    // Klicken auf das Frageelement
    await questionElement.click();

    // Überprüfen, ob das Frageelement gefunden wurde
    if (questionElement) {
        // CSS-Selektor für die Antwortoptionen
        const optionsSelector = `.field input[type="radio"][item-oid="${itemFieldOID}"], .field select[type="select"][item-oid="${itemFieldOID}"]`;
        const optionsElements = await itemFieldElement.findElements(By.css(optionsSelector));

        // Überprüfen, ob mindestens eine Antwortoption gefunden wurde
        if (optionsElements.length > 0) {
            // Wenn mehr als 5 Optionen vorhanden sind, wird ein Dropdown-Menü verwendet
            if (optionsElements.length > 5) {
                const selectElement = await itemFieldElement.findElement(By.css('.field select[type="select"][value="${codedValue}"]'));
                await selectElement.sendKeys(answersText);
            } else {
                // Wenn weniger als oder genau 5 Optionen vorhanden sind, werden Radio-Buttons verwendet
                const radioButtonElement = await itemFieldElement.findElement(By.css(`.field input[type="radio"][value="${codedValue}"]`));
                //const labelText = await radioLabelElement.getText();
                await radioButtonElement.click();
            }
            console.log(`Answered question "${questionText}" with answer "${answersText}"`);
        } else {
            console.error(`No answer options found for question "${questionText}"`);
        }
    } else {
        console.error(`Question "${questionText}" not found`);
    }
}

// Überwacht kontinuierlich das aktuelle Formular
async function monitorFormChanges(currentForm) {
    while (true) {
        if (currentForm !== previousForm) {
            await pressNextButton();
            previousForm = currentForm;
        }

        await sleep(1000);
    }
}

// Funktion zum Drücken des Weiter-Buttons
async function pressNextButton() {
    const nextButtonId = "clinicaldata-next-button";
    const nextButton = await global.driver.findElement(By.id(nextButtonId));
    await nextButton.click();
}

// Funktion zum Warten für eine bestimmte Zeit
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function waitForPopup(driver) {
    while (true) {
        try {
            // Überprüfen, ob ein Pop-up-Fenster vorhanden ist
            const handles = await driver.getAllWindowHandles();
            
            // Wenn mehr als ein Fenstergriff gefunden wird, gibt es ein Pop-up-Fenster
            if (handles.length > 1) {
                // Pop-up-Fenster gefunden, Tests anhalten
                console.log('Pop-up-Fenster gefunden. Tests werden angehalten.');
                
                // Hier können Sie zusätzlichen Code einfügen, um Ihre Tests anzuhalten
                // Zum Beispiel: await driver.wait(until.stalenessOf(driver.findElement(By.css('popup-selector'))));
                
                // Brechen Sie die Schleife ab, um zu verhindern, dass der Code weiter ausgeführt wird
                break;
            }
        } catch (error) {
            // Fehler beim Überprüfen auf Pop-up-Fenster, Fehlerbehandlung hier einfügen
            console.error('Fehler beim Überprüfen auf Pop-up-Fenster:', error.message);
        }

        // Warten Sie eine bestimmte Zeit, bevor Sie das nächste Mal überprüfen
        await sleep(1000); // Warten Sie 1 Sekunde, bevor Sie erneut überprüfen
    }
}


async function generateTests(driver) {
    const testGenerator = new extractTestCases();
    const testCases = testGenerator.extractTestCasesFromHTML('./tests/spec/utils/ODM_testCases_Screener_3.html');

    const Driver = driver;
    //waitForPopup (driver);

    // Definiere Tests basierend auf den Testfällen
    for (const testCase of testCases) {
        const testCaseID = testCase.testCaseID;
        const testCaseDescription = `Testcase: ${testCaseID}`;

        // Erstelle den `describe`-Block für den aktuellen Testfall
        describe(testCaseDescription, () => {
            for (const testItem of testCase.testItems) {
                const { rootOID, questionText, answersText, dataType, methodOID, CodeList, conditionOID} = testItem;

                // Erhalte die Selektoren mithilfe der Klasse extractTestCases
                const studyEventSelector = testGenerator.getStudyEventSelector(rootOID.split('-')[0]);
                const formSelector = testGenerator.getFormSelector(rootOID.split('-')[1]);
                const itemGroupContentSelector = testGenerator.getItemGroupContentSelector(rootOID.split('-')[2]);
                const itemFieldSelector = testGenerator.getItemFieldSelector(rootOID.split('-')[3]);

                // Test durchführen
                test(testItem.questionText, async () => {

                    //console.log("studyEventSelector:", studyEventSelector);
                    console.log("formSelector:", formSelector);
                    //console.log("itemGroupContentSelector:", itemGroupContentSelector);
                    console.log("itemFieldSelector:", itemFieldSelector);

                    await monitorFormChanges(formSelector);

                    const isVisible = await checkVisibilityAndClick(Driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID);
                    //isVisible = true;
                    if (isVisible) {
                        await driver.sleep(1000);
                        console.log(`Element sichtbar: ${questionText}`);

                        if (CodeList !== 'None' || dataType === 'boolean') {
                            // Wenn eine CodeList vorhanden ist, wählen Sie eine Antwort aus, die mit answersText übereinstimmt
                            await selectAnswer( itemFieldSelector, testItem);
                            
                        } else if (CodeList == 'None' && methodOID == 'None'){
                            console.log(`Input field`);
                        }
        
                        if (methodOID !== 'None') {
                            // Hier wird der Text im HTML-Element abgerufen und mit dem answersText verglichen
                            const htmlElementText = this.getHtmlElementText(formOID, itemGroupContentOID, itemFieldOID);
                            if (htmlElementText === answersText) {
                                console.log(`Output: ${answersText} matches expected text for question: ${questionText}`);
                            } else {
                                console.log(`Output: ${answersText} does not match expected text for question: ${questionText}`);
                            }
                        }
                    } else {
                        console.log(`Element nicht sichtbar: ${questionText}`);
                    }
                });
            }
        });
    }
}


module.exports = generateTests;