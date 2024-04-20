const extractTestCases = require('./extractTestCases.js');
const ClinicalDataSection = require('../../pageObjects/clinicalDataSection');
const interactWithMessageModal = require('./alertHandler');
const { By } = require('selenium-webdriver');
const fs = require('fs');

let previousForm = null; // Globale Variable für das aktuelle Formular
let isPopupHandlerRunning = false;
let popupHandlerInterval;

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
        await ensureVisible(formElement);
        
        //const itemGroupContentElement = await driver.findElement(By.css(itemGroupContentSelector));
        const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

        // Überprüfen, ob die Condition erfüllt ist
        const isConditionMet = conditionOID === 'None' || conditionOID.includes('Condition is met');

        // Falls das Item nicht sichtbar ist und die Condition erfüllt ist, durch Klicken auf Study-Event und Form sichtbar machen
        if (itemFieldElement && isConditionMet) {
            //console.log('Item is now visible after clicking Study-Event and Form.');
            return true;
        } else {
            console.log('Item is not visible probably the condition is not met.');
            return false;
        }
    } catch (error) {
        console.error('Error:', error.message);
    }
}

async function selectAnswer(itemFieldSelector, testItem) {
    const { rootOID, questionText, answersText, codedValue } = testItem;
    const itemFieldOID = rootOID.split('-')[3];
    const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

    // Finden des Frageelements innerhalb des Elternelements
    const questionTextSelector = '.item-question label';
    const questionElement = await itemFieldElement.findElement(By.css(questionTextSelector));

    // Klicken auf das Frageelement
    await questionElement.click();

    if (questionElement) {
        // CSS-Selektoren für die verschiedenen Antworttypen
        const radioTypSelector = `.field input[type="radio"][item-oid="${itemFieldOID}"]`;
        const selectTypSelector = `.field select[type="select"][item-oid="${itemFieldOID}"]`;
        const inputTypSelector = `.field input[type="text"][item-oid="${itemFieldOID}"]`;

        // Elemente für die verschiedenen Antworttypen finden
        const radioElements = await itemFieldElement.findElements(By.css(radioTypSelector));
        const selectElements = await itemFieldElement.findElements(By.css(selectTypSelector));
        const inputElements = await itemFieldElement.findElements(By.css(inputTypSelector));

        // Überprüfen, welcher Antworttyp vorhanden ist und entsprechend handeln
        if (radioElements.length > 0) {
            // Radio-Buttons vorhanden
            await clickRadioButton(radioElements, codedValue);
        } else if (selectElements.length > 0) {
            // Dropdown-Menü vorhanden
            await selectDropdownOption(selectElements, answersText);
        } else if (inputElements.length > 0) {
            // Texteingabefeld vorhanden
            await fillInput(inputElements, answersText);
        } else {
            console.error(`No answer options found for question "${questionText}"`);
        }
    } else {
        console.error(`Question "${questionText}" not found`);
    }
}

async function checkAnswer (itemFieldSelector, testItem){

    const { rootOID, questionText, answersText, codedValue } = testItem;
    const itemFieldOID = rootOID.split('-')[3];

    const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

    // Finden des Frageelements innerhalb des Elternelements
    const questionTextSelector = '.item-question label';
    const questionElement = await itemFieldElement.findElement(By.css(questionTextSelector));

    // Klicken auf das Frageelement
    await questionElement.click();

    const inputTypSelector = `.field input[type="text"][item-oid="${itemFieldOID}"]`;
    const inputElement = await itemFieldElement.findElements(By.css(inputTypSelector));
    const ElementText = inputElement.getAttribute('value');
    const Text = inputElement.getText();

    console.log(`ElementText: ${ElementText}`);
    console.log(`ElementText: ${Text}`);

    return ElementText;
}

async function clickRadioButton(radioElements, value) {
    for (const radioElement of radioElements) {
        const radioValue = await radioElement.getAttribute('value');
        if (radioValue === value) {
            await radioElement.click();
            break;
        }
    }
}

async function selectDropdownOption(selectElements, optionText) {
    for (const selectElement of selectElements) {
        await selectElement.click();
        await selectElement.sendKeys(optionText);
    }
}

async function fillInput(inputElements, text) {
    for (const inputElement of inputElements) {
        await inputElement.sendKeys(text);
    }
}

// Funktion zum Drücken des Weiter-Buttons
async function pressNextButton(driver) {
    const nextButtonId = "clinicaldata-next-button";
    const nextButton = await driver.findElement(By.id(nextButtonId));
    await nextButton.click();
    await sleep(1000);
}

// Funktion zum Warten für eine bestimmte Zeit
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function generateTests(driver) {
    const Driver = driver;
    const testGenerator = new extractTestCases();
    const clinicalDataSection = new ClinicalDataSection(global.driver);
    const testCases = testGenerator.extractTestCasesFromHTML('./tests/spec/utils/ODM_testCases_Screener_3.html');


    //waitForPopup (driver);
    let testCaseCounter = 0;

    // Definiere Tests basierend auf den Testfällen
    for (const testCase of testCases) {
        const testCaseID = testCase.testCaseID;
        const testCaseDescription = `Testcase: ${testCaseID}`;
        let testItemsCounter = 0;


        // Erstelle den `describe`-Block für den aktuellen Testfall
        describe(testCaseDescription, () => {

            beforeAll( async () => {

                sleep(1000);            
                await clinicalDataSection.enterSubjectInSubjectsColumn(`${testCaseID}`);
                sleep(1000);   
            });

            afterEach(async () => {
            });

            afterAll( async () => {
            });
            
            for (const testItem of testCase.testItems) {
                const { rootOID, questionText, answersText, dataType, methodOID, CodeList, conditionOID} = testItem;

                const formId = rootOID.split('-')[1];
                const studyEventId = rootOID.split('-')[0];
                
                // Überprüfen, ob sich die Form-ID geändert hat
                
                // Erhalte die Selektoren mithilfe der Klasse extractTestCases
                const studyEventSelector = testGenerator.getStudyEventSelector(rootOID.split('-')[0]);
                const formSelector = testGenerator.getFormSelector(rootOID.split('-')[1]);
                const itemGroupContentSelector = testGenerator.getItemGroupContentSelector(rootOID.split('-')[2]);
                const itemFieldSelector = testGenerator.getItemFieldSelector(rootOID.split('-')[3]);
           
                // Test durchführen
                test(testItem.questionText, async () => {
           
                    //await startPopupHandler(driver);
                    if (formId !== previousForm) {
                        
                        if (testItemsCounter == 0)
                        {
                            previousForm = formId;
                        } else{
                            // Wenn sich die Form-ID geändert hat, navigieren Sie zur nächsten Form
                            console.log("pressNextButton: pressed  testItemsCounter = ", testItemsCounter);
                            await pressNextButton(driver);
                            // Aktualisieren Sie die aktuelle Form-ID
                        }
                    }

                    //console.log("studyEventSelector:", studyEventSelector);
                    console.log("formSelector:", formSelector);
                    //console.log("itemGroupContentSelector:", itemGroupContentSelector);
                    console.log("itemFieldSelector:", itemFieldSelector);

                    //await monitorFormChanges(formSelector);

                    const isVisible = await checkVisibilityAndClick(Driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID);
                    
                    if (isVisible) {
                        await driver.sleep(2000);
                        console.log(`Element: "${questionText}" ist sichtbar:`);
                    
                        if (methodOID === 'None') {
                            // Wenn eine CodeList vorhanden ist, wählen Sie eine Antwort aus, die mit answersText übereinstimmt
                            await selectAnswer(itemFieldSelector, testItem);
                        } else {
                            // Hier wird der Text im HTML-Element abgerufen und mit dem answersText verglichen
                            const htmlElementText = checkAnswer(itemFieldSelector, testItem);
                            if (htmlElementText === answersText) {
                                console.log(`Output: ${htmlElementText} matches expected text for question: ${answersText}`);
                            } else {
                                console.log(`Output: ${htmlElementText} does not match expected text for question: ${answersText}`);
                            }
                        }
                    } else {
                        console.log(`Element nicht sichtbar: ${questionText}`);
                    }  
                    
                    testItemsCounter++;
                    //await stopPopupHandler();
                    interactWithMessageModal(Driver);
                });
            }
        });

        testCaseCounter++;
        sleep(5000);
    }
}

module.exports = generateTests;