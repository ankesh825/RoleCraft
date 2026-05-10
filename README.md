# AI Resume Analyzer

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Java](https://img.shields.io/badge/Java-17-orange.svg)
![Build](https://img.shields.io/badge/build-Maven-green.svg)

A complete, modern, professional, fully working Java desktop application that analyzes resumes, extracts keywords, scores ATS compatibility, and provides intelligent AI-like suggestions based on targeted job roles.

## 1. Project Overview

AI Resume Analyzer is designed to help job seekers optimize their resumes for Applicant Tracking Systems (ATS). By leveraging intelligent keyword extraction, formatting checks, and role-specific skill matching, the application assigns comprehensive scores and provides actionable feedback.

This project was built to demonstrate:
- Advanced Java Development (Java 17)
- Object-Oriented Programming principles
- Modern Desktop UI/UX using Swing and FlatLaf
- Document Parsing (PDF and DOCX)
- Regex and Pattern Matching
- Data Serialization (JSON)

## 2. Features

- **Multi-format Support:** Seamlessly read and extract text from `.pdf` and `.docx` files.
- **Intelligent Keyword Extraction:** Automatically detects programming languages, frameworks, tools, and soft skills.
- **Role-based Matching:** Compare resumes against roles like Java Developer, Frontend Developer, Data Analyst, etc.
- **ATS Compatibility Scoring:** Generates an overall score out of 100 based on formatting, technical skills, and communication.
- **AI Suggestions Engine:** Provides personalized, actionable feedback to improve the resume.
- **Modern Dashboard:** Track historical analysis data, average scores, and recent activity.
- **Beautiful UI:** Premium dark theme powered by FlatLaf with custom-painted metric charts and smooth layouts.
- **Export Capabilities:** Export detailed analysis reports to `.txt`.

## 3. Technologies Used

- **Java 17:** Core programming language.
- **Java Swing:** Desktop GUI framework.
- **FlatLaf:** Modern Look and Feel library for a premium dark theme.
- **Apache PDFBox:** Extraction of text from PDF documents.
- **Apache POI:** Extraction of text from Word (DOCX) documents.
- **Gson:** JSON serialization for local history storage.
- **Maven:** Dependency and build management.

## 4. Installation Guide

### Prerequisites
- JDK 17 or higher installed
- Maven 3.6+ installed
- IDE (IntelliJ IDEA or Eclipse)

### Steps to Run
1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/AIResumeAnalyzer.git
   ```
2. Navigate to the project directory:
   ```bash
   cd AIResumeAnalyzer
   ```
3. Build the project using Maven:
   ```bash
   mvn clean install
   ```
4. Run the application:
   ```bash
   mvn exec:java
   ```
   *(Alternatively, open the project in your IDE and run `src/main/java/com/resumeanalyzer/Main.java`)*

## 5. Folder Structure

```
src/
└── main/
    └── java/
        └── com/
            └── resumeanalyzer/
                ├── analytics/    # Scoring algorithms and keyword extractors
                ├── model/        # Data POJOs (Resume, ScoreResult)
                ├── parser/       # PDF and DOCX parsing logic
                ├── service/      # Facades and business logic
                ├── storage/      # JSON file I/O for history
                ├── ui/           # Custom Swing components and layout
                ├── utils/        # Constants and helpers
                └── Main.java     # Application entry point
```

## 6. Future Improvements

- Integrate OpenAI/Gemini APIs for true NLP-based analysis.
- Support for detailed graphical exports (PDF reports with charts).
- Cloud storage integration for history sync.
- Drag-and-drop file upload capabilities within the UI.

## 7. Resume Description

**AI Resume Analyzer Desktop Application** | *Java 17, Swing, Maven, Apache PDFBox, POI*
- Architected and developed a complete desktop application to analyze resumes and simulate ATS parsing algorithms.
- Implemented robust file parsing for PDF and DOCX formats utilizing Apache PDFBox and POI, achieving high-accuracy text extraction.
- Engineered an analytics layer using Regex and custom dictionaries to calculate ATS, technical, and communication scores.
- Designed a modern, responsive UI with FlatLaf, integrating custom-painted Java2D charts and data visualization.
- Persisted user sessions and historical data locally using Google Gson for JSON serialization.

## 8. Author

Developed by a highly motivated Software Engineer passionate about Java and creating practical, user-centric tools.

## 9. License

This project is licensed under the MIT License.
