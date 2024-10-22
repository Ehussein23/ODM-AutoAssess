# Base Image: Node.js für das Frontend und Python für das Backend
FROM node:18

# # Install Python und notwendige Pakete
# RUN apt-get update && \
#     apt-get install -y python3 python3-pip python3-venv


# # Installiere wkhtmltopdf
# # RUN wget https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6-1/wkhtmltox_0.12.6-1.bionic_amd64.deb && \
# #     dpkg -i wkhtmltox_0.12.6-1.bionic_amd64.deb && \
# #     apt-get -y install -f && \
# #     rm wkhtmltox_0.12.6-1.bionic_amd64.deb

# # Kopiere Chrome und ChromeDriver aus dem lokalen Projektverzeichnis
# # Angenommen, Chrome und ChromeDriver sind in den Verzeichnissen 'config/Chrome/' und 'config/chromeDriver/'
# #COPY config/Chrome/chrome.exe /usr/local/bin/chrome
# COPY config/chromeDriver/chromedriver.exe /usr/local/bin/chromedriver 

# # Setze die Berechtigungen
# #RUN chmod +x /usr/local/bin/chrome /usr/local/bin/chromedriver

# # Setze das Arbeitsverzeichnis im Container
# WORKDIR /app

# # Kopiere package.json und requirements.txt in das Arbeitsverzeichnis
# COPY package.json ./
# COPY requirements.txt requirements.txt

# # Installiere Node.js-Abhängigkeiten (Frontend und JS-Tools)
# RUN npm install

# # Erstelle eine virtuelle Python-Umgebung und installiere Python-Abhängigkeiten
# RUN python3 -m venv /app/venv
# ENV PATH="/app/venv/bin:$PATH"
# RUN pip install --no-cache-dir wheel
# RUN pip install --no-cache-dir -r requirements.txt

# # Kopiere den restlichen Code in das Arbeitsverzeichnis
# COPY . .

# # Exponiere den Port für Flask
# EXPOSE 5000

# # Startbefehl: Starte Flask-Backend und Frontend
# CMD ["python", "web_app/run.py"]

















# # Base Image: Node.js for the frontend and Python for the backend
# FROM node:18

# # Install necessary dependencies like Python, Chrome, and wkhtmltopdf
# RUN apt-get update && \
#     apt-get install -y python3 python3-pip python3-venv libx11-xcb1 libxcomposite1 libxcursor1 \
#     libxdamage1 libxi6 libxtst6 libnss3 libxrandr2 libasound2 libatk1.0-0 libgtk-3-0 libgbm-dev \
#     ca-certificates fonts-liberation libappindicator3-1 xdg-utils lsb-release unzip wkhtmltopdf --no-install-recommends

# # Set the working directory inside the container
# WORKDIR /app

# # Copy the Chrome and ChromeDriver binaries from your local project into the container
# COPY config/chrome/ /usr/local/bin/chrome/
# COPY config/chromeDriver/ /usr/local/bin/chromeDriver/

# # Provide execution permissions to Chrome and ChromeDriver
# RUN chmod +x /usr/local/bin/chrome/chrome.exe /usr/local/bin/chromeDriver/chromedriver.exe

# # Copy package.json and requirements.txt into the container
# COPY package.json ./
# COPY requirements.txt ./

# # Install Node.js dependencies for the frontend
# RUN npm install

# # Set up a Python virtual environment and install Python dependencies
# RUN python3 -m venv /app/venv
# ENV PATH="/app/venv/bin:$PATH"

# # Install wheel
# RUN pip install --no-cache-dir wheel

# # Install dependencies from requirements.txt
# RUN pip install --no-cache-dir -r requirements.txt


# # Copy the rest of the application code
# COPY . .

# # Set environment variables for Selenium, Chrome, and wkhtmltopdf
# ENV CHROME_BIN=/usr/local/bin/chrome/chrome.exe
# ENV CHROMEDRIVER_BIN=/usr/local/bin/chromeDriver/chromedriver.exe
# ENV WKHTMLTOPDF_PATH=/usr/bin/wkhtmltopdf

# # Expose Flask port
# EXPOSE 5000

# # Command to start Flask (adjust based on your project)
# CMD ["python", "web_app/run.py"]







# Base Image: Node.js für das Frontend und Python für das Backend
FROM node:18

# Install necessary dependencies like Python, Chrome, and other utilities
RUN apt-get update && \
    apt-get install -y python3 python3-pip python3-venv unzip xvfb xauth xfonts-base xfonts-75dpi \
    libx11-xcb1 libxcomposite1 libxcursor1 libxdamage1 libxi6 libxtst6 \
    libnss3 libxrandr2 libasound2 libatk1.0-0 libgtk-3-0 libgbm-dev \
    ca-certificates fonts-liberation libappindicator3-1 xdg-utils lsb-release --no-install-recommends

# Install Google Chrome
RUN wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && \
    dpkg -i google-chrome-stable_current_amd64.deb || apt-get -f install -y && \
    rm google-chrome-stable_current_amd64.deb

# Install ChromeDriver
RUN CHROME_DRIVER_VERSION=`curl -sS chromedriver.storage.googleapis.com/LATEST_RELEASE` && \
    wget -O /tmp/chromedriver.zip http://chromedriver.storage.googleapis.com/$CHROME_DRIVER_VERSION/chromedriver_linux64.zip && \
    unzip /tmp/chromedriver.zip -d /usr/local/bin/ && \
    rm /tmp/chromedriver.zip

# Set environment variables for Selenium and Chrome
ENV CHROME_BIN=/usr/bin/google-chrome
ENV CHROMEDRIVER_BIN=/usr/local/bin/chromedriver

# Set the working directory
WORKDIR /app

# Copy package.json and requirements.txt into the container
COPY package.json ./ 
COPY requirements.txt ./ 

# Install Node.js dependencies
RUN npm install

# Set up Python virtual environment and install dependencies
RUN python3 -m venv /app/venv
ENV PATH="/app/venv/bin:$PATH"

# Install Python dependencies
RUN pip install --no-cache-dir wheel
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Expose the Flask port
EXPOSE 5000

# Run tests with Selenium
CMD ["xvfb-run", "--server-args=-screen 0 1920x1080x24", "python", "web_app/run.py"]

