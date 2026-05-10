package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.model.ScoreResult;

import java.util.List;

/**
 * Generates AI-like suggestions based on resume analysis results.
 */
public class SuggestionsEngine {

    public void generateSuggestions(ScoreResult result) {
        Resume resume = result.getResume();
        
        // 1. Missing Skills Suggestions
        List<String> missing = resume.getMissingSkills();
        if (!missing.isEmpty()) {
            StringBuilder sb = new StringBuilder("Consider adding the following missing skills for the '")
                               .append(result.getJobRole()).append("' role: ");
            for (int i = 0; i < missing.size(); i++) {
                sb.append(missing.get(i));
                if (i < missing.size() - 1) sb.append(", ");
            }
            sb.append(".");
            result.addSuggestion(sb.toString());
        } else {
            result.addSuggestion("Great job! You have all the core skills for the '" + result.getJobRole() + "' role.");
        }

        // 2. Formatting Suggestions
        if (result.getFormattingScore() < 70) {
            result.addSuggestion("Your resume formatting score is low. Ensure it has enough content (at least 500 characters) and standard sections.");
        }
        
        if (resume.getEmails().isEmpty() || resume.getPhoneNumbers().isEmpty()) {
            result.addSuggestion("Critical contact information is missing. Ensure your email and phone number are clearly visible.");
        }

        // 3. Action-Oriented AI Suggestions (Mock AI feel)
        if (result.getOverallScore() < 60) {
            result.addSuggestion("Try adding more measurable achievements (e.g., 'Increased performance by 20%') to strengthen your experience section.");
        } else if (result.getOverallScore() > 80) {
            result.addSuggestion("Your resume is very strong. To make it perfect, ensure your GitHub or Portfolio links are included.");
        }
    }
}
