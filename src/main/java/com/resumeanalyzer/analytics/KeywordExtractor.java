package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.utils.Constants;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Extracts skills, emails, and phone numbers from raw resume text.
 */
public class KeywordExtractor {

    // Regex for email matching (supports modern TLDs)
    private static final String EMAIL_REGEX = "[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,24}";
    // Regex for phone number matching
    private static final String PHONE_REGEX = "(?:\\+?\\d{1,3}[-.\\s]?)?(?:\\(\\d{2,4}\\)|\\d{2,4})[-.\\s]?\\d{3,4}[-.\\s]?\\d{3,4}";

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
            // Use explicit alphanumeric/symbol boundaries so skills like C++, C#, and Node.js match accurately
            String escapedSkill = Pattern.quote(skill.toLowerCase());
            Pattern pattern = Pattern.compile("(?<![a-z0-9_])" + escapedSkill + "(?![a-z0-9_+#])", Pattern.CASE_INSENSITIVE);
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
