const extractTestCases = require('./extractTestCases.js');
const ClinicalDataSection = require('../pageObjects/clinicalDataSection.js');
const interactWithMessageModal = require('./alertHandler.js');
const {selectAnswer, checkAnswer} = require('./chooesCheckAnswers.js');
const { By } = require('selenium-webdriver');
const fs = require('fs');
const path = require('path');

let previousForm = null; // Globale Variable für das aktuelle Formular

async function generateTests(driver, envFilePath) {
    let testFilePath;
    const testGenerator = new extractTestCases();
    const clinicalDataSection = new ClinicalDataSection(global.driver);
    //const testCases = testGenerator.extractTestCasesFromHTML('./tests/spec/utils/ODM_testCases_Screener_3_10Cases.html');

    //const filePath = path.resolve(__dirname, 'utils', 'ScreenerPsychosomatischesKonsil_metadata_Version2.xml');
    //const filePath = path.join(__dirname, '..', '..', 'web_Front_end', 'generated_files', 'test_cases.html');
    
    let fileName = 'new_test_cases.html'; // Dateiname
    testFilePath = path.join(envFilePath, fileName);
    
    const testCases = testGenerator.extractTestCasesFromHTML(testFilePath);

    //waitForPopup (driver);
    let testCaseCounter = 0;

    // Definiere Tests basierend auf den Testfällen
    for (const testCase of testCases) {
        const testCaseID = testCase.testCaseID;
        const testCaseDescription = `Testcases: ${testCaseID}`;
        let testItemsCounter = 0;
        let Counter = 0;


        // Erstelle den `describe`-Block für den aktuellen Testfall
        describe(testCaseDescription, () => {

            beforeAll( async () => {         
                await clinicalDataSection.enterSubjectInSubjectsColumn(`${testCaseID}`);
                await driver.sleep(300);
            });

            afterEach(async () => {
                Counter++;
                // Überprüfen, ob das Nachrichtenmodal sichtbar ist, bevor der Alert Handler aufgerufen wird
                /*const modalElement = await isModalVisible( driver,'#message-modal');
                if (modalElement) {
                    await interactWithMessageModal(driver);
                }*/
                console.log("Jetzt after each .................................................");
                try {
                    await interactWithMessageModal(driver);
                } catch (info) {
                    console.info('No interacting with message modal:', info.message);
                }
            });

            afterAll( async () => {
                await pressNextButton(driver);
                await driver.sleep(300);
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
                        await pressNextButton(driver);
                        // Aktualisieren Sie die aktuelle Form-ID
                    }

                    //console.log("studyEventSelector:", studyEventSelector);
                    console.log("formSelector:", formSelector);
                    //console.log("itemGroupContentSelector:", itemGroupContentSelector);
                    console.log("itemFieldSelector:", itemFieldSelector);

                    //await monitorFormChanges(formSelector);

                    const isVisible = await checkVisibilityAndClick(driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID, clinicalDataSection, Counter);

                    if (isVisible) {

                        await driver.sleep(300);

                        expect(isVisible).toBeTruthy();
                        console.log(`Element: "${questionText}" ist sichtbar:`);
                    
                        if (methodOID === 'None') {
                            await driver.sleep(50);
                            // Wenn eine CodeList vorhanden ist, wählen Sie eine Antwort aus, die mit answersText übereinstimmt
                            await selectAnswer(driver, itemFieldSelector, testItem);
                            await driver.sleep(300);

                        } else {
                            await driver.sleep(300);
                            //expect(htmlElementText).toMatch(regex);
                            // Hier wird der Text im HTML-Element abgerufen und mit dem answersText verglichen
                            const htmlElementText = await checkAnswer(driver, itemFieldSelector, testItem);
                            // Remove double quotes from htmlElementText and escapedAnswersText
                            const cleanHtmlElementText = htmlElementText.replace(/"/g, '');
                            const cleanAnswersText = answersText.replace(/"/g, '');

                            expect(cleanHtmlElementText).toBe(cleanAnswersText);

                            //expect(htmlElementText).toMatch(answersText);
                            await driver.sleep(300);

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

async function checkVisibilityAndClick( driver, studyEventSelector, formSelector, itemFieldSelector, conditionOID, clinicalDataSection, Counter) {
    try {
        const studyEventElement = await driver.findElement(By.css(studyEventSelector));
        await ensureVisible(studyEventElement, "study");
        
        // Formular wird nur beim ersten Aufruf dieser Funktion aktualisiert
        const formElement = await driver.findElement(By.css(formSelector));
        await ensureVisible(formElement, "Form"); 
        if(Counter === 0){
            await clinicalDataSection.selectGermanLanguage();
            await driver.sleep(500);
            await interactWithMessageModal(driver);
            console.log(Counter);
        }   
        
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
    await sleep(800);
}

// Funktion zum Warten für eine bestimmte Zeit
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

module.exports = generateTests;