// Function to run the Allure server
function runAllureServer() {
    // Send an AJAX request to generate the Allure report and start the web server
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/run_allure_server", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4 && xhr.status === 200) {
            // Successful response received
            showNotification("Test reports are executed in a new window.");
        }
    };
    xhr.send(JSON.stringify({}));
}

// Function to enable the "Generate Allure Report" button
function enableAllureButton() {
    var allureButton = document.getElementById('generate-allure-btn');
    allureButton.disabled = false;
    allureButton.style.backgroundColor = 'rgb(68, 152, 173)';
}

// Function to disable the "Generate Allure Report" button
function disableAllureButton() {
    var allureButton = document.getElementById('generate-allure-btn');
    allureButton.disabled = true;
    allureButton.style.backgroundColor = '#ccc';  // Gray background for disabled button
}

// Function to empty the allure-results folder
function emptyFolder() {
    var folderPath = 'allure-results';
    $.allure-results({
        url: '/empty_folder',  // Flask route to empty the folder
        type: 'POST',
        data: { folder_path: folderPath },
        success: function(response) {
            console.log('Folder successfully emptied');
        },
        error: function(xhr, status, error) {
            console.error('Error emptying folder:', error);
        }
    });
}

// Function to run the Selenium tests
function runSeleniumTests() {
    // Send an AJAX request to execute the tests
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/run_selenium_tests", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4 && xhr.status === 200) {
            // Successful response received
            showNotification("Selenium tests are running in a new terminal window.");
        }
    };
    xhr.send(JSON.stringify({}));
    enableAllureButton();
}

// Function to show a notification
function showNotification(message) {
    // Create a notification element
    var notification = document.createElement('div');
    notification.textContent = message;
    notification.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); padding: 20px; background-color: #4caf50; color: #fff; border-radius: 5px; box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2); z-index: 9999; width: 300px; height: 150px; display: flex; justify-content: center; align-items: center; text-align: center;';
    // Add the notification to the body
    document.body.appendChild(notification);

    // Hide the notification after 3 seconds
    setTimeout(function() {
        document.body.removeChild(notification);
    }, 3000);
}

// Event listener for the "OK" button
document.getElementById('ok-button').addEventListener('click', onOkButtonClick);

// Function to be called when the "OK" button is clicked
function onOkButtonClick() {
    // Call various functions
    disableAllureButton();
    emptyFolder();
}

// Function to load logs
function loadLogs() {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", "/get_logs", true);
    xhr.onreadystatechange = function () {
        if (xhr.readyState === 4) {
            var logContainer = document.getElementById("log-container");
            if (xhr.status === 200) {
                var response = JSON.parse(xhr.responseText);
                logContainer.innerText = response.log_content;
            } else {
                logContainer.innerText = "Error loading logs: " + xhr.status;
            }
        }
    };
    xhr.send();
}

// Function to toggle the visibility of main content
function toggleMainContent(event) {
    var mainContentFrame = event.target.closest('.main-content-frame');
    var toggleArrow = mainContentFrame.querySelector('.toggle-arrow');
    
    if (mainContentFrame.classList.contains('show')) {
        mainContentFrame.classList.remove('show');
        toggleArrow.innerHTML = '&#x25BC;'; // Down arrow
    } else {
        mainContentFrame.classList.add('show');
        toggleArrow.innerHTML = '&#x25B2;'; // Up arrow
    }
}

// Add event listeners to toggle buttons
document.querySelectorAll('.toggleButton').forEach(button => {
    button.addEventListener('click', toggleMainContent);
});

