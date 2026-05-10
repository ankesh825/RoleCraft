package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.utils.Constants;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Extracts skills, emails, and phone numbers from raw resume text.
 */
public class KeywordExtractor {

    // Regex for basic email matching
    private static final String EMAIL_REGEX = "[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,6}";
    // Regex for basic phone number matching (simplified)
    private static final String PHONE_REGEX = "\\+?\\d{1,4}?[-.\\s]?\\(?\\d{1,3}?\\)?[-.\\s]?\\d{1,4}[-.\\s]?\\d{1,4}[-.\\s]?\\d{1,9}";

    public void extractKeywords(Resume resume) {
        String text = resume.getRawText();
        if (text == null || text.isEmpty()) return;

        extractSkills(resume, text);
        extractEmails(resume, text);
        extractPhoneNumbers(resume, text);
    }

    private void extractSkills(Resume resume, String text) {
        String lowerText = text.toLowerCase();
        
        for (String skill : Constants.ALL_SKILLS) {
            // Using regex to match whole words only to avoid partial matches (e.g. "C" in "Mac")
            // Handle special characters in skills like C++ or Node.js
            String escapedSkill = Pattern.quote(skill.toLowerCase());
            Pattern pattern = Pattern.compile("\\b" + escapedSkill + "\\b", Pattern.CASE_INSENSITIVE);
            Matcher matcher = pattern.matcher(lowerText);
            
            if (matcher.find()) {
                resume.addSkill(skill);
            }
        }
    }

    private void extractEmails(Resume resume, String text) {
        Pattern pattern = Pattern.compile(EMAIL_REGEX);
        Matcher matcher = pattern.matcher(text);
        while (matcher.find()) {
            resume.addEmail(matcher.group());
        }
    }

    private void extractPhoneNumbers(Resume resume, String text) {
        Pattern pattern = Pattern.compile(PHONE_REGEX);
        Matcher matcher = pattern.matcher(text);
        while (matcher.find()) {
            resume.addPhoneNumber(matcher.group());
        }
    }
}
