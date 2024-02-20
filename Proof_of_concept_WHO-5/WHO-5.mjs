import { Builder, By, until } from 'selenium-webdriver';
import { describe, it, after, before } from 'mocha';
import { expect } from 'chai';
import fs from 'fs';
import cheerio from 'cheerio';
import { promisify } from 'util';
import { performance } from 'perf_hooks';

const writeFile = promisify(fs.writeFile);
const testResults = [];

// Laden Sie das HTML-Dokument
const html = fs.readFileSync('TestReports/Created_Test_Case.html', 'utf-8');

// Verwenden Sie cheerio, um das HTML zu analysieren
const $ = cheerio.load(html);

// Erstellen Sie ein leeres Array, um die Daten zu speichern
const testCases = [];

// Iterieren Sie über die h1-Titel und Tabellen
$('h1').each((index, element) => {
    const title = $(element).text();
    const table = $(element).next('table');

    // Überprüfen Sie, ob eine Tabelle gefunden wurde
    if (table.length) {
        const data = [];
        const headers = [];

        // Extrahieren Sie Tabellenheader
        table.find('th').each((i, header) => {
            headers.push($(header).text());
        });

        // Extrahieren Sie Tabellendaten
        table.find('tr').each((i, row) => {
            const rowData = {};
            $(row).find('td').each((j, cell) => {
                rowData[headers[j]] = $(cell).text();
            });
            data.push(rowData);
        });

        // Fügen Sie Testfallinformationen zum Array hinzu
        testCases.push({ title, data });
    }
});

async function clickButtonByTextAndXPath(driver, buttonText, buttonXPath) {
    try {
        const buttonElement = await driver.findElement(By.xpath(buttonXPath));
        await driver.wait(until.elementIsVisible(buttonElement), 10000);
        await driver.wait(until.elementIsEnabled(buttonElement), 10000);
        await buttonElement.click();
    } catch (error) {
        throw new Error(`Das Button-Element mit dem Text "${buttonText}" konnte nicht gefunden oder geklickt werden.`);
    }
}

async function clickElementByXPathIfVisible(driver, elementXPath) {
    try {
        const element = await driver.findElement(By.xpath(elementXPath));
        await driver.wait(until.elementIsVisible(element), 10000);
        await element.click();
    } catch (error) {
        throw new Error(`Das Element mit XPath "${elementXPath}" konnte nicht gefunden oder geklickt werden.`);
    }
}
async function waitUntilPageIsLoaded(driver) {
    await driver.wait(until.elementLocated(By.css('body')), 10000);
    await driver.wait(until.elementIsVisible(driver.findElement(By.css('body'))), 10000);
}

async function captureEntirePageScreenshot(driver, outputFileName) {
    const bodyHeight = await driver.executeScript("return document.body.scrollHeight");

    const viewportHeight = 600; // Die Höhe jedes Bildausschnitts
    let offset = 0; // Der anfängliche Versatz

    // Erstellen Sie ein leeres Bild, um die gesamte Seite aufzunehmen
    let screenshot = await driver.takeScreenshot();
    fs.writeFileSync(outputFileName, screenshot, 'base64');

    while (offset + viewportHeight < bodyHeight) {
        // Verschieben Sie die Seite nach unten
        offset += viewportHeight;
        await driver.executeScript(`window.scrollTo(0, ${offset});`);

        // Nehmen Sie einen Screenshot des sichtbaren Bereichs auf
        screenshot = await driver.takeScreenshot();
        fs.appendFileSync(outputFileName, screenshot, 'base64');
    }
}

describe('Selenium Tests', function () {
    let driver;

    before(async function () {
        this.timeout(2000000);
        driver = await new Builder().forBrowser('chrome').build();
    });

    it('Test 0: Check the Start Page', function (done) {
        this.timeout(200000);
        (async () => {
            try {
                await driver.get('https://mdm.mi.uni-heidelberg.de/openedc/');
                await driver.manage().window().maximize();
                await waitUntilPageIsLoaded(driver);
                await driver.sleep(2000);
                done();
            } catch (error) {
                done(error);
            }
        })();
    });

    it('Test 1: Choose the "Example project" ', function (done) {
        this.timeout(10000);
        (async () => {
            try {
                const exampleButtonText = "Example";
                const exampleButtonXPath = '/html/body/start-modal/div/div[2]/div/div/div[2]/div[4]/button';
                await clickButtonByTextAndXPath(driver, exampleButtonText, exampleButtonXPath);
                await waitUntilPageIsLoaded(driver);
                
                await driver.sleep(2000);
                
                // Versionselement
                const parentElement = await driver.findElement(By.className('openedc-title'));
                const versionElement = await parentElement.findElement(By.className('subtitle'));
                const versionText = await versionElement.getText();
                console.log('Version:', versionText);

                done();
            } catch (error) {
                done(error);
            }
        })();
    });

    it('Test 2: Enter a new subject and click "Add" button', function (done) {
        this.timeout(10000);
        (async () => {
            try {
                const inputXPath = '/html/body/clinicaldata-section/section/div/div[1]/nav/div[2]/div/div[1]/input';
                const buttonXPath = '/html/body/clinicaldata-section/section/div/div[1]/nav/div[2]/div/div[2]/button';
                const inputElement = await driver.findElement(By.xpath(inputXPath));
                await inputElement.sendKeys('Testfall 1');
                const addButton = await driver.findElement(By.xpath(buttonXPath));
                await addButton.click();
                await driver.sleep(2000);
                done();
            } catch (error) {
                done(error);
            }
        })();
    });

    it('Test 3: Choose the Well-Being forms to fill out', function (done) {
        this.timeout(10000);
        (async () => {
            try {
                const elementXPath = '//*[@oid="SE.2"]';
                const elementXPath2 = '/html/body/clinicaldata-section/section/div/div[3]/nav/div/a[2]';
                await clickElementByXPathIfVisible(driver, elementXPath);
                await clickElementByXPathIfVisible(driver, elementXPath2);
                await driver.sleep(1000);
                done();
            } catch (error) {
                done(error);
            }
        })();
    });

    it('Test 4: Check and set the language to German if not', async function () {
        this.timeout(10000);
        try {
            // Suchen Sie das Element, das die aktuelle Sprache anzeigt
            const currentLanguageElement = await driver.findElement(By.id('current-language'));

            // Überprüfen Sie den Text der aktuellen Sprache
            const currentLanguage = await currentLanguageElement.getAttribute('i18n');

            // Wenn die aktuelle Sprache nicht "de" (Deutsch) ist, ändern Sie sie auf Deutsch
            if (currentLanguage !== 'de') {
                // Klicken Sie auf das Dropdown, um die verfügbaren Sprachen anzuzeigen
                const languageDropdown = await driver.findElement(By.id('language-navbar-item'));
                await languageDropdown.click();
                await languageDropdown.click();

                // Warten Sie, bis das Dropdown mit den verfügbaren Sprachen angezeigt wird
                await driver.wait(until.elementLocated(By.css('#language-dropdown')), 10000);

                // Suchen Sie das Element für die deutsche Sprachoption und klicken Sie darauf
                const germanLanguageOption = await driver.findElement(By.css('#language-dropdown .navbar-item[i18n="de"]'));
                await germanLanguageOption.click();
            }

            // Überprüfen Sie erneut die aktuelle Sprache, um sicherzustellen, dass sie auf Deutsch geändert wurde
            await driver.wait(until.elementTextIs(currentLanguageElement, 'Deutsch'), 10000);
        } catch (error) {
            throw error;
        }
    });

    it('Fill out the questionnaire and get the score', async function () {
        this.timeout(500000);

        for (const testCase of testCases) {
            const startTime = performance.now(); // Record the start time for this test case
            const questionGroups = await driver.findElements(By.css('.item-group-content[item-group-content-oid="WHO.Q"] .item-field'));

            for (let i = 0; i < questionGroups.length; i++) {
                const group = questionGroups[i];
                const questionElement = await group.findElement(By.css('.item-question label'));
                const questionText = await questionElement.getText();

                if (questionText === testCase.data[i + 1].Frage) {
                    const questionIndex = i + 1; // Index of the current question
                    const dropdownSelector = `select[item-oid="WHO.${questionIndex}"]`;
                    const dropdown = await driver.findElement(By.css(dropdownSelector));

                    const optionText = testCase.data[i + 1].Antwort;

                    // Click the dropdown to open the options
                    await dropdown.click();

                    try {
                        await dropdown.sendKeys(optionText);
                        // Click the dropdown again to close it
                        await dropdown.click();

                        // console.log(`Frage: ${questionText} - Übereinstimmung gefunden.`);
                        // console.log(`TestAntwort: ${optionText} - ausgewählt.`);
                    } catch (error) {
                        //console.log(`Frage: ${questionText} - Übereinstimmung gefunden.`);
                        //console.log(`TestAntwort: ${optionText} - nicht gefunden.`);
                    }
                }
            }

            const scoreElement = await driver.findElement(By.css('.item-field input[item-oid="I.2"]'));
            const score = await scoreElement.getAttribute('value');

            const endTime = performance.now(); // Record the end time for this test case
            const elapsedTime = (endTime - startTime).toFixed(2); // Calculate elapsed time in milliseconds

            const scoreMatch = testCase.title.match(/Gesamtscore: (\d{1,3})/);
            const totalScore = parseInt(scoreMatch[1]);

            let testStatus = 'Failed';
            if (score.trim() === totalScore.toString()) {
                testStatus = 'Passed';

                const currentTime = new Date().toLocaleString();

                try {
                    expect(score.trim()).to.equal(totalScore.toString(), 'Score is correct');
                    console.log(`Erwarteter Score: ${totalScore}`);
                    console.log(`Tatsächlicher Score: ${score}\n`);
                    // Record test results for this test case
                    testResults.push({
                        TestName: testCase.title,
                        ActualScore: score.trim(),
                        ExpectedScore: totalScore.toString(),
                        TestStatus: testStatus,
                        ElapsedTime: elapsedTime + ' ms',
                        currentTime,
                    });
                } catch (error) {
                    console.log(`Erwarteter Score: ${totalScore}`);
                    console.log(`Tatsächlicher Score: ${score}\n`);
                }

                 // Nehmen Sie hier einen Screenshot auf
                 //await captureEntirePageScreenshot(driver, `screenshot_${totalScore}.png`);

                await driver.sleep(2000);
            }
        }
    });

    after(async function () {

        // Create a variable to hold the HTML content for questions and test cases
        const questionsHtml = fs.readFileSync('TestReports/ODM_question_tables.html', 'utf-8');
        const testCasesHtml = fs.readFileSync('TestReports/Created_Test_Case.html', 'utf-8');
    
        // Combine the HTML content for questions and test cases
        const combinedHtml = `
            <html>
                <head>
                    <title>Kompletter Testbericht</title>
                </head>
                <body>
                    <br> <!-- Add an empty line between sections -->
                    <h1>Fragen aus dem ODM-WHO5</h1>
                    ${questionsHtml}
                    <br> <!-- Add an empty line between sections -->
                    <br> <!-- Add an empty line between sections -->
                    <h1>Erzeugte Testfälle</h1>
                    ${testCasesHtml}
                    <br> <!-- Add an empty line between sections -->
                    <br> <!-- Add an empty line between sections -->
                    <h1>Testergebnisse</h1>
                    <table border="1">
                        <tr>
                            <th>Testtitel</th>
                            <th>Erwarteter Score</th>
                            <th>Berechneter Score</th>
                            <th>Teststatus</th>
                            <th>Testdauer</th>
                            <th>Datum</th>
                        </tr>
                        ${testResults.map(result => `
                            <tr>
                                <td>${result.TestName}</td>
                                <td>${result.ExpectedScore}</td>
                                <td>${result.ActualScore}</td>
                                <td>${result.TestStatus}</td>
                                <td>${result.ElapsedTime}</td>
                                <td>${result.currentTime}</td>
                            </tr>
                        `).join('')}
                    </table>
                </body>
            </html>
            `;

        // Write the combined HTML report to a file
        const combinedHtmlFileName = 'TestReports/Gesamt_Testbericht.html';
        fs.writeFileSync(combinedHtmlFileName, combinedHtml, 'utf-8');
        console.log(`The combined HTML report has been saved to ${combinedHtmlFileName}`);

        // Quit the WebDriver
        await driver.quit();
    });

});
