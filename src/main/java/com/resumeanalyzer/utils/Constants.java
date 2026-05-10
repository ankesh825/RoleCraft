package com.resumeanalyzer.utils;

import java.awt.Color;
import java.util.Arrays;
import java.util.List;

/**
 * Global application constants.
 */
public class Constants {
    // App Info
    public static final String APP_NAME = "AI Resume Analyzer";
    public static final String VERSION = "1.0.0";

    // Supported Job Roles
    public static final String ROLE_JAVA_DEV = "Java Developer";
    public static final String ROLE_FRONTEND_DEV = "Frontend Developer";
    public static final String ROLE_BACKEND_DEV = "Backend Developer";
    public static final String ROLE_DATA_ANALYST = "Data Analyst";
    public static final String ROLE_SOFTWARE_ENGINEER = "Software Engineer";

    public static final List<String> JOB_ROLES = Arrays.asList(
        ROLE_JAVA_DEV, ROLE_FRONTEND_DEV, ROLE_BACKEND_DEV, ROLE_DATA_ANALYST, ROLE_SOFTWARE_ENGINEER
    );

    // Dictionary Paths (could be files in future, using static lists for now)
    public static final List<String> ALL_SKILLS = Arrays.asList(
        "Java", "Python", "C++", "C#", "JavaScript", "TypeScript", "HTML", "CSS", "React", "Angular", "Vue",
        "Spring Boot", "Node.js", "Express", "Django", "Flask", "SQL", "MySQL", "PostgreSQL", "MongoDB", "NoSQL",
        "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Git", "Jenkins", "CI/CD", "Linux", "REST API", "GraphQL",
        "Data Analysis", "Machine Learning", "Pandas", "NumPy", "TensorFlow", "Scikit-Learn", "Agile", "Scrum",
        "Communication", "Leadership", "Problem Solving", "Teamwork"
    );

    // Custom UI Colors
    public static final Color PRIMARY_COLOR = new Color(79, 70, 229); // Indigo 600
    public static final Color SECONDARY_COLOR = new Color(16, 185, 129); // Emerald 500
    public static final Color BACKGROUND_DARK = new Color(15, 23, 42); // Slate 900
    public static final Color PANEL_DARK = new Color(30, 41, 59); // Slate 800
    public static final Color TEXT_LIGHT = new Color(248, 250, 252); // Slate 50
    public static final Color TEXT_MUTED = new Color(148, 163, 184); // Slate 400

    public static final Color SCORE_EXCELLENT = new Color(34, 197, 94); // Green 500
    public static final Color SCORE_GOOD = new Color(234, 179, 8); // Yellow 500
    public static final Color SCORE_POOR = new Color(239, 68, 68); // Red 500
}
