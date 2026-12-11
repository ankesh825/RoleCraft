package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.model.ScoreResult;

/**
 * Calculates ATS compatibility and formatting scores.
 */
public class ATSScorer {

    public void calculateScore(Resume resume, ScoreResult result) {
        String text = resume.getRawText();
        int length = text != null ? text.length() : 0;
        
        // 1. Formatting Score
        int formatScore = 100;
        if (length < 500) {
            formatScore -= 40; // Too short
        } else if (length > 4000) {
            formatScore -= 20; // Too long
        }
        if (resume.getEmails().isEmpty()) {
            formatScore -= 20; // Missing contact info
        }
        if (resume.getPhoneNumbers().isEmpty()) {
            formatScore -= 10;
        }
        result.setFormattingScore(Math.max(0, formatScore));

        // 2. Technical Score: match against role-required skills rather than unrelated skills
        int missing = resume.getMissingSkills().size();
        int totalExtracted = resume.getExtractedSkills().size();
        int matchedRequired = 0;
        if (missing == 0 && totalExtracted > 0) {
            matchedRequired = Math.max(totalExtracted, 1);
        }
        int techScore = 0;
        if ((totalExtracted + missing) > 0) {
            // Penalize missing required skills heavily while giving credit for verified skills
            int requiredPool = Math.max(missing + Math.min(totalExtracted, 5), 1);
            double requiredCoverage = (double) (requiredPool - missing) / requiredPool;
            techScore = (int) Math.round(requiredCoverage * 100.0);
        }
        result.setTechnicalScore(Math.min(100, Math.max(0, techScore)));

        // 3. Communication Score
        // Mock logic: presence of soft skills
        int commScore = 60; // baseline
        if (resume.getExtractedSkills().contains("Communication")) commScore += 15;
        if (resume.getExtractedSkills().contains("Leadership")) commScore += 15;
        if (resume.getExtractedSkills().contains("Teamwork")) commScore += 10;
        result.setCommunicationScore(Math.min(100, commScore));

        // 4. ATS Score (Overall formatting + keyword density)
        int atsScore = (formatScore + techScore) / 2;
        result.setAtsScore(atsScore);

        // 5. Overall Score
        int overall = (formatScore * 20 + techScore * 40 + commScore * 10 + atsScore * 30) / 100;
        result.setOverallScore(overall);
    }
}
