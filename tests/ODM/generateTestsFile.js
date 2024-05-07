const extractTestCases = require('./extractTestCases.js');
const ClinicalDataSection = require('../pageObjects/clinicalDataSection');
const interactWithMessageModal = require('./alertHandler');
const { By } = require('selenium-webdriver');
const fs = require('fs');

let previousForm = null; // Globale Variable für das aktuelle Formular

async function generateTests(driver) {
    const Driver = driver;
    const testGenerator = new extractTestCases();
    const clinicalDataSection = new ClinicalDataSection(global.driver);
    //const testCases = testGenerator.extractTestCasesFromHTML('./tests/spec/utils/ODM_testCases_Screener_3_10Cases.html');

    const path = require('path');
    //const filePath = path.resolve(__dirname, 'utils', 'ScreenerPsychosomatischesKonsil_metadata_Version2.xml');
    const filePath = path.join(__dirname, '..', '..', 'web_Front_end', 'generated_files', 'test_cases.html');
    const testCases = testGenerator.extractTestCasesFromHTML(filePath);

    //waitForPopup (driver);
    let testCaseCounter = 0;

    // Definiere Tests basierend auf den Testfällen
    for (const testCase of testCases) {
        const testCaseID = testCase.testCaseID;
        const testCaseDescription = `Testcases: ${testCaseID}`;
        let testItemsCounter = 0;


        // Erstelle den `describe`-Block für den aktuellen Testfall
        describe(testCaseDescription, () => {

            beforeAll( async () => {         
                await clinicalDataSection.enterSubjectInSubjectsColumn(`${testCaseID}`);
                await driver.sleep(1000);   
            });

            afterEach(async () => {
                // Überprüfen, ob das Nachrichtenmodal sichtbar ist, bevor der Alert Handler aufgerufen wird
                /*const modalElement = await isModalVisible( Driver,'#message-modal');
                if (modalElement) {
                    await interactWithMessageModal(Driver);
                }*/
                console.log("Jetzt after each .................................................");
                try {
                    await interactWithMessageModal(Driver);
                } catch (info) {
                    console.info('No interacting with message modal:', info.message);
                }
            });

            afterAll( async () => {
                await pressNextButton(Driver);
                await driver.sleep(1000);
                console.log("Jetzt after all .................................................");

            });
            
            for (const testItem of testCase.testItems) {
                const { rootOID, questionText, answersText, dataType, methodOID, CodeList, conditionOID} = testItem;

                const formId = rootOID.split('-')[1];
                const currentForm = formId;
                const studyEventId = rootOID.split('-')[0];
                
                // Überprüfen, ob sich die Form-ID geändert hat
                
                // Erhalte die Selektoren mithilfe der Klasse extractTestCases
                const studyEventSelector = testGenerator.getStudyEventSelector(rootOID.split('-')[0]);
                const formSelector = testGenerator.getFormSelector(rootOID.split('-')[1]);
                const itemGroupContentSelector = testGenerator.getItemGroupContentSelector(rootOID.split('-')[2]);
                const itemFieldSelector = testGenerator.getItemFieldSelector(rootOID.split('-')[3]);
        
                // Test durchführen
                test(testItem.questionText, async () => {

                    if (testItemsCounter !== 0 && previousForm !== currentForm){
                        // Wenn sich die Form-ID geändert hat, navigieren Sie zur nächsten Form
                        console.log(previousForm, currentForm,"pressNextButton: pressed  testItemsCounter = ", testItemsCounter);
                        await pressNextButton(Driver);
                        // Aktualisieren Sie die aktuelle Form-ID
                    }

                    //console.log("studyEventSelector:", studyEventSelector);
                    console.log("formSelector:", formSelector);
                    //console.log("itemGroupContentSelector:", itemGroupContentSelector);
                    console.log("itemFieldSelector:", itemFieldSelector);

                    //await monitorFormChanges(formSelector);

                    const isVisible = await checkVisibilityAndClick(Driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID);
                    
                    /*if (!answersText.includes('not visible') ){
                        expect(isVisible).toBeFalsy();
                    }*/

                    //await interactWithMessageModal(Driver);

                    if (isVisible) {
                        await driver.sleep(500);

                        expect(isVisible).toBeTruthy();
                        console.log(`Element: "${questionText}" ist sichtbar:`);
                    
                        if (methodOID === 'None') {
                            // Wenn eine CodeList vorhanden ist, wählen Sie eine Antwort aus, die mit answersText übereinstimmt
                            await selectAnswer(Driver, itemFieldSelector, testItem);
                            //await driver.sleep(1000);

                        } else {
                            await driver.sleep(500);
                            //expect(htmlElementText).toMatch(regex);
                            // Hier wird der Text im HTML-Element abgerufen und mit dem answersText verglichen
                            const htmlElementText = await checkAnswer(Driver, itemFieldSelector, testItem);
                            // Remove double quotes from htmlElementText and escapedAnswersText
                            const cleanHtmlElementText = htmlElementText.replace(/"/g, '');
                            const cleanAnswersText = answersText.replace(/"/g, '');

                            expect(cleanHtmlElementText).toBe(cleanAnswersText);

                            //expect(htmlElementText).toMatch(answersText);
                            await driver.sleep(500);

                            if (htmlElementText === answersText) {
                                console.log(`Output: ${htmlElementText} matches expected text for question: ${answersText}`);
                            } else {
                                console.log(`Output: ${htmlElementText} does not match expected text for question: ${answersText}`);
                            }
                        }
                    } else if (!answersText.includes('not visible') ){
                        expect(isVisible).toBeFalsy(); 
                        console.log(`Element nicht sichtbar: ${questionText}`);
                    } 
                    testItemsCounter++;
                    previousForm = currentForm;    
                });
            }
        });

        testCaseCounter++;
    }
}



async function checkVisibilityAndClick( driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID) {
    try {
        const studyEventElement = await driver.findElement(By.css(studyEventSelector));
        await ensureVisible(studyEventElement, "study");
        
        // Formular wird nur beim ersten Aufruf dieser Funktion aktualisiert
        const formElement = await driver.findElement(By.css(formSelector));
        await ensureVisible(formElement, "Form");
        
        //const itemGroupContentElement = await driver.findElement(By.css(itemGroupContentSelector));
        const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));

        // Check if the element is visible
        const isDisplayed = await itemFieldElement.isDisplayed();

        if (isDisplayed) {
            // Element is visible, you can proceed with further actions
            console.log('Element is found and Displayed.');
        } else {
            // Element is not visible, handle accordingly
            console.log('Element is found but not Displayed.');
        }
        // Überprüfen, ob die Condition erfüllt ist
        //const isConditionMet = conditionOID === 'None' || conditionOID.includes('Condition is met');

        // Falls das Item nicht sichtbar ist und die Condition erfüllt ist, durch Klicken auf Study-Event und Form sichtbar machen
        //if (itemFieldElement && isConditionMet) {
        if ( isDisplayed && itemFieldElement) {
            //console.log('Item is now visible after clicking Study-Event and Form.');
            return true;
        } else {
            console.log('Item is not visible probably the condition is not met.');
            return false;
        }
    } catch (error) {
        //console.error('Error:', error.message);
        return false;
    }
}

async function ensureVisible(element, str) {
    const classAttributeValue = await element.getAttribute('class');
    const isActive = classAttributeValue.includes('is-active');
    if (!isActive) {

        await element.click();
        console.log(str + '..................ensureVisible................... clicked');
            
        //await driver.sleep(1000);
    }
}

// Funktion zum Drücken des Weiter-Buttons
async function pressNextButton(driver) {
    const nextButtonId = "clinicaldata-next-button";
    const nextButton = await driver.findElement(By.id(nextButtonId));
    //const nextButton = await driver.findElement(By.id("//button[@id='clinicaldata-next-button' and @onclick='loadNextFormData()']"))
    await nextButton.click();
    await sleep(1000);
}

// Funktion zum Warten für eine bestimmte Zeit
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function selectAnswer(driver, itemFieldSelector, testItem) {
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
            await selectDropdownOption(selectElements, codedValue);
        } else if (inputElements.length == 1) {
            // Texteingabefeld vorhanden
            await fillInput(inputElements, answersText);
        } else {
            console.error(`No answer options found for question "${questionText}"`);
        }
    } else {
        console.error(`Question "${questionText}" not found`);
    }
}

async function checkAnswer (driver, itemFieldSelector, testItem){

    console.log(`checkAnswer started ........................................................ label`);

    const { rootOID } = testItem;
    const itemFieldOID = rootOID.split('-')[3];

    const itemFieldElement = await driver.findElement(By.css(itemFieldSelector));
    if (itemFieldElement){
    await itemFieldElement.click();
    }
    
    // Find the question element within the parent element
    const questionTextSelector = '.item-question label';
    const questionElement = await itemFieldElement.findElement(By.css(questionTextSelector));

    if (itemFieldElement) {

        // Click on the question element
        await questionElement.click();

        const inputTypeSelector = `.field input[type="text"][item-oid="${itemFieldOID}"]`;
        const inputElement = await itemFieldElement.findElement(By.css(inputTypeSelector));
        
        // Get the value and text of the input element
        const elementValue = await inputElement.getAttribute('value');
        const receivedString = elementValue.replace(/&quot;/g, '');
        console.log(`Web-Element value: ${elementValue}`);

        return receivedString;

    } else{
        return ;
    }

}

async function clickRadioButton(radioElements, value) {
    //expect(radioElements).toContain(value);
    for (const radioElement of radioElements) {
        const radioValue = await radioElement.getAttribute('value');
        if (radioValue === value) {
            await radioElement.click();
            break;
        }
    }
}

async function selectDropdownOption(selectElements, value) {
    for (const selectElement of selectElements) {

        // Find all option elements within the dropdown
        const optionElements = await selectElement.findElements(By.css('option'));

        // Iterate over each option element to find the one with the desired value
        for (const optionElement of optionElements) {
            const optionValue = await optionElement.getAttribute('value');
            const optionText = await optionElement.getText();

            // If the option value matches the desired value, select it and break the loop
            if (optionValue === value) {
                await selectElement.sendKeys(optionText);
                return; // Exit the function once the option is selected
            }
        }

        // Click the dropdown to open it
        await selectElement.click();
    }
}

async function fillInput(inputElements, text) {
    for (const inputElement of inputElements) {
        await inputElement.sendKeys(text);
    }
}

async function isModalVisible(driver, modalSelector) {
    try {
        // Überprüfen, ob das Element im DOM vorhanden ist
        const modalElement = await driver.wait(until.elementLocated(By.css('#message-modal')), 1000);
        
        // Überprüfen, ob das Element die CSS-Klasse is-active hat
        const isActiveClass = await modalElement.getAttribute('class').includes('is-active');
        
        // Überprüfen, ob das übergeordnete Element sichtbar ist
        const parentElement = await modalElement.findElement(By.xpath('..'));
        const isParentVisible = await parentElement.isDisplayed();
        
        // Das Modal ist sichtbar, wenn es im DOM ist, die Klasse is-active hat und das übergeordnete Element sichtbar ist
        return isActiveClass && isParentVisible;
    } catch (error) {
        // Wenn das Element nicht gefunden wird, ist es nicht sichtbar
        return false;
    }
}

module.exports = generateTests;