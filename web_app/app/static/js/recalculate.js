document.getElementById('recalculate-button').addEventListener('click', function () {
    fetch('/recalculate_test_cases', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === "success") {
            document.getElementById('newtestcases-frame').innerHTML = data.new_test_cases_html;
        } else {
            console.error("Error:", data.message);
        }
    })
    .catch(error => {
        console.error("Error:", error);
    });
});
