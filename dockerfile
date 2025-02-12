# Use a minimal Debian-based image
FROM debian:bullseye-slim

# Install necessary dependencies and OpenJDK 11
RUN apt-get update && apt-get install -y \
    curl \
    wget \
    gnupg \
    ca-certificates \
    unzip \
    openjdk-11-jre \
    lsb-release \
    libx11-6 \
    libxcomposite1 \
    libxrandr2 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libappindicator3-1 \
    libnspr4 \
    libnss3 \
    libgdk-pixbuf2.0-0 \
    libxss1 \
    libgbm1 \
    libasound2 \
    python3 \
    python3-pip \
    python3-venv \ 
    graphviz \ 
    && curl -fsSL https://dl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | tee -a /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update && apt-get install -y google-chrome-stable \
    && LATEST=$(curl -sSL https://chromedriver.storage.googleapis.com/LATEST_RELEASE) \
    && wget -N https://chromedriver.storage.googleapis.com/$LATEST/chromedriver_linux64.zip \
    && unzip chromedriver_linux64.zip -d /usr/local/bin/ \
    && rm chromedriver_linux64.zip \
    && rm -rf /var/lib/apt/lists/*

# Copy package.json and package-lock.json to install dependencies
COPY package.json package-lock.json ./

# Install Node.js and npm
RUN curl -sL https://deb.nodesource.com/setup_14.x | bash - \
    && apt-get install -y nodejs \
    && node -v \
    && npm -v
    
# Install Allure via npm (alternative method if needed)
RUN npm install -g allure-commandline

# Set environment variables for Chrome and ChromeDriver
ENV CHROME_BIN="/usr/bin/google-chrome"
ENV CHROME_DRIVER="/usr/local/bin/chromedriver"

# Set Python environment variable for the virtual environment
ENV VIRTUAL_ENV=/app/.venv
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# Set the working directory
WORKDIR /app

# Copy the application code into the container
COPY . .

# Install Node.js dependencies (from package.json)
RUN npm install

# Install Python dependencies (from requirements.txt)
RUN python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

# Expose the port your app will run on
EXPOSE 5000 5001

# Start the Flask app
CMD ["python3", "web_app/run.py"]
