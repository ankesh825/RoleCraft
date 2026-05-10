package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.utils.Constants;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Matches extracted skills against required skills for a job role.
 */
public class SkillMatcher {

    public void matchSkills(Resume resume, String jobRole) {
        List<String> requiredSkills = getRequiredSkillsForRole(jobRole);
        List<String> extractedSkills = resume.getExtractedSkills();
        
        List<String> missingSkills = new ArrayList<>();
        
        for (String required : requiredSkills) {
            boolean found = false;
            for (String extracted : extractedSkills) {
                if (required.equalsIgnoreCase(extracted)) {
                    found = true;
                    break;
                }
            }
            if (!found) {
                missingSkills.add(required);
            }
        }
        
        resume.setMissingSkills(missingSkills);
    }
    
    /**
     * Returns a mock list of required skills based on the role.
     * In a real application, this might come from a database or API.
     */
    private List<String> getRequiredSkillsForRole(String role) {
        if (Constants.ROLE_JAVA_DEV.equals(role)) {
            return Arrays.asList("Java", "Spring Boot", "SQL", "Git", "REST API");
        } else if (Constants.ROLE_FRONTEND_DEV.equals(role)) {
            return Arrays.asList("JavaScript", "HTML", "CSS", "React", "Git");
        } else if (Constants.ROLE_BACKEND_DEV.equals(role)) {
            return Arrays.asList("Java", "Node.js", "SQL", "Docker", "REST API");
        } else if (Constants.ROLE_DATA_ANALYST.equals(role)) {
            return Arrays.asList("Python", "SQL", "Data Analysis", "Pandas", "Machine Learning");
        } else if (Constants.ROLE_SOFTWARE_ENGINEER.equals(role)) {
            return Arrays.asList("Java", "Python", "SQL", "Git", "Problem Solving", "Agile");
        }
        return new ArrayList<>(); // default empty
    }
}
