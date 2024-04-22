// alertHandler.js
const { By, until } = require('selenium-webdriver');

async function interactWithMessageModal(driver) {
    // Warte, bis das Modal sichtbar ist
    const modal = await driver.wait(until.elementLocated(By.css('#message-modal')), 10000);
    await driver.wait(until.elementIsVisible(modal), 10000);

    // Finde den Titel und die Nachricht im Modal
    //const modal = await driver.findElement(By.css('#message-modal'));
    const title = await modal.findElement(By.css('.subtitle')).getText(); 
    const message = await modal.findElement(By.css('.mb-5')).getText();

    console.log('Modal Title:', title);
    console.log('Modal Message:', message);

    if (title.includes('Hinweis') || title.includes('Note')) {
        // Klicke auf den "Okay" Button
        const okayButton = await modal.findElement(By.xpath('.//button[contains(text(), "Okay")]'));
        await okayButton.click();
        console.log('Button "Okay" wurde geklickt.');
    } else if (title.includes('Formular schließen') || title.includes('Close form')) {
        // Für die zweite Nachricht: Klicke auf den "Schließen mit Speichern" Button
        const saveButton = await modal.findElement(By.css('.buttons.is-centered button:nth-child(1)'));
        await saveButton.click();
        console.log('Button "Schließen mit Speichern" wurde geklickt.');
    } else {
        //console.log('Unbekannte Nachricht. Keine Interaktion durchgeführt.');
    }
}

// Export the handleAlerts function
module.exports = interactWithMessageModal;
