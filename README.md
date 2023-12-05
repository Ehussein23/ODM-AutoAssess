Dies ist ein Proof-of-Concept-Ansatz für die automatisierte Prüfung von WHO-5 Fragebögen
(https%3A%2F%2Fwww.psykiatri-regionh.dk%2Fwho-5%2FDocuments%2FWHO5_German.pdf)
Im ersten Schritt wird WHO-5 ODM gelesen, die Fragen und Antwortoptionen werden extrahiert und die gewünschte Anzahl von zufälligen Testfällen wird erstellt. Hierfür muss die Datei "Read_Extract_Generate.py" ausgeführt werden.

Achtung! Der ODM-Pfad sollte in Codezeile 10 durch einen lokalen Pfad ersetzt werden.
Es wird nun nach der Anzahl der benötigten Testfälle gefragt. Dazu muss ein ganzzahliger Wert angegeben werden
Hier werden zwei HTML-Dateien im Ordner "TestReports" hinterlegt: "ODM_question_tables" mit den Tabellen für die extrahierten Fragen und Antwortmöglichkeiten und eine "Created_Test_Case"-Datei mit zufälligen Testfällen

**Im zweiten Schritt sollte der Befehl  ausgeführt ** werden, um Selenium-Tests mit den zuvor definierten Testfällen im Chrome-Browser auszuführen und ein vollständiges Testprotokoll (mit Screenshots) zu erstellen. Das Testprotokoll wird im gleichen "TestReports"-Ordner als "Gesamt_Testbericht" hinterlegt.
