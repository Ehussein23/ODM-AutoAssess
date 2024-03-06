const SeleniumTestGenerator = require('./seleniumTestGenerator.js');

const testGenerator = new SeleniumTestGenerator();
const testCases = testGenerator.extractTestCasesFromHTML('./ODM_testCases_Screener_3.html');

/*testCases.forEach(item => {
    item.testItems.forEach(testItem => {
        // Hier können Sie auf die Daten in jedem Testelement zugreifen
        console.log(testItem);
    });
});*/


console.log(testCases[0].testCaseID);
testCases[0].testItems.forEach(testItem => {
    // Hier können Sie auf die Daten in jedem Testelement zugreifen
    console.log(testItem);
});


//console.log(testCases[4].testCaseID);