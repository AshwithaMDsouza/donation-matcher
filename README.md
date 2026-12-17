# Intelligent Donation Matching and Resource Distribution System

## 1. Project Overview

The **Intelligent Donation Matching and Resource Distribution System** is a web-based platform designed to connect donors with NGOs and communities that require essential resources.

The system helps donors contribute items such as food, clothes, blankets, books, and stationery. It uses an AI/ML-based matching mechanism to identify suitable donations for requests based on item category, quantity, location, and urgency.

The platform also includes a chatbot to assist users and an RPA-based automation module to manage notifications and generate reports.

## 2. Objectives

- To connect donors with NGOs and people in need.
- To simplify the donation and resource-request process.
- To automatically match donations with suitable requests.
- To prioritize requests based on urgency and availability.
- To provide chatbot assistance to users.
- To automate notification processing and report generation.

## 3. Team Members
1.Anuj Shetty
2.Ashitha Koloth Shashidhar
3.Ashton Nishan Fernandes
4.Ashwitha Monalisa Dsouza


## 4. System Architecture

The following diagram represents the overall architecture of the proposed system and the interaction between its different modules.

![System Architecture](docs/architecture.png)

## 5. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web application framework |
| SQLite | Database management |
| HTML, CSS, JavaScript | Frontend development |
| Scikit-learn | Text similarity and matching |
| Pandas | Data handling |
| UiPath | Robotic Process Automation |
| Git and GitHub | Version control and collaboration |

## 6. System Modules

### Module 1: Database and User Management

- Handles user registration and login.
- Maintains donor and NGO information.
- Stores donation and resource-request details.
- Uses SQLite to store and retrieve application data.

### Module 2: AI/ML-Based Matching and Resource Allocation

- Matches available donations with resource requests.
- Considers item descriptions, quantity, location, and urgency.
- Uses TF-IDF vectorization and cosine similarity for text matching.
- Calculates a weighted matching score to identify suitable matches.

The matching score considers:

- Text similarity – 40%
- Quantity – 20%
- Distance – 25%
- Urgency – 15%

The system uses these factors to rank suitable donation-request pairs.

### Module 3: Chatbot

- Provides assistance to users.
- Responds to common questions using predefined rules and keyword-based processing.
- Helps users understand the platform and its features.

### Module 4: RPA and Automation

- Processes pending notifications.
- Supports automated notification handling.
- Helps generate reports.
- Uses Python automation and a UiPath workflow for notification processing.

## 7. Working of the System

1. Users register and log in to the platform.
2. Donors enter the details of items they wish to donate.
3. NGOs or recipients submit requests for required resources.
4. The matching module analyses available donations and requests.
5. Suitable matches are identified based on the matching score.
6. Users can view the matching information through the platform.
7. The chatbot provides assistance when required.
8. The automation module processes notifications and supports report generation.

## 8. Application Screenshots

The following screenshots show the different interfaces and functionalities of the application.

### 8.1 Login Page

![Login Page](docs/screenshots/login.png)

### 8.2 Donor Dashboard

![Donor Dashboard](docs/screenshots/donor-dashboard.png)

### 8.3 NGO Dashboard

![NGO Dashboard](docs/screenshots/ngo-dashboard.png)

### 8.4 Donation Management

![Donation Management](docs/screenshots/donation.png)

### 8.5 AI/ML Matching

![AI/ML Matching](docs/screenshots/matching.png)

### 8.6 Chatbot

![Chatbot](docs/screenshots/chatbot.png)

### 8.7 Admin Dashboard

![Admin Dashboard](docs/screenshots/admin.png)

## 9. Installation and Execution

### Prerequisites

- Python 3.x
- Git
- A code editor such as Visual Studio Code

### Steps to Run the Project

**Step 1: Clone the repository**

```bash
git clone https://github.com/AshwithaMDsouza/donation-matcher.git
```

**Step 2: Navigate to the project folder**

```bash
cd donation-matcher
```

**Step 3: Create a virtual environment**

```bash
python -m venv venv
```

**Step 4: Activate the virtual environment**

For Windows:

```bash
venv\Scripts\activate
```

**Step 5: Install the required dependencies**

```bash
pip install -r requirements.txt
```

**Step 6: Initialize and populate the database with demo data**

```bash
python seed.py
```

Run this step once when setting up the demo database.

**Step 7: Start the application**

```bash
python app.py
```

Open the local URL displayed in the terminal in your browser.

## 10. Demo Accounts

The application includes demo accounts for testing the different user roles.

| Role | Email |
|---|---|
| Admin | admin@demo.com |
| Donor | ravi@demo.com |
| NGO | hope@demo.com |

Use the credentials configured in the project for these accounts.

## 11. RPA and Automation

The project includes an RPA module to support automated notification processing.

The automation module:

- Retrieves pending notifications.
- Processes notification information.
- Supports email notifications when SMTP settings are configured.
- Uses UiPath for workflow-based automation.

## 12. Limitations

- Matching accuracy depends on the quality and completeness of the entered information.
- The matching mechanism uses text similarity and weighted criteria rather than a separately trained predictive model.
- Email notifications require valid SMTP configuration.
- The chatbot currently uses predefined rules and keyword-based responses.

## 13. Future Enhancements

- Integrating a more advanced machine learning model.
- Improving location-based matching.
- Adding real-time notifications.
- Supporting online payment and donation tracking.
- Improving chatbot responses using advanced NLP techniques.
- Developing a mobile application.

## 14. Conclusion

The Intelligent Donation Matching and Resource Distribution System provides a common platform for donors and NGOs to connect and exchange essential resources. By combining database management, AI/ML-based matching, chatbot assistance, and RPA automation, the system aims to make the donation process more organized, efficient, and accessible.

The project demonstrates how different technologies can be integrated to address a real-world social problem.
