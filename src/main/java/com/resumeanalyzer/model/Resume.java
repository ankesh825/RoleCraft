package com.resumeanalyzer.model;

import java.util.ArrayList;
import java.util.List;

/**
 * Represents a parsed resume with its extracted content and metadata.
 */
public class Resume {
    private String fileName;
    private String filePath;
    private String rawText;
    
    private List<String> extractedSkills;
    private List<String> missingSkills;
    private List<String> education;
    private List<String> experience;
    private List<String> emails;
    private List<String> phoneNumbers;

    public Resume(String fileName, String filePath) {
        this.fileName = fileName;
        this.filePath = filePath;
        this.rawText = "";
        this.extractedSkills = new ArrayList<>();
        this.missingSkills = new ArrayList<>();
        this.education = new ArrayList<>();
        this.experience = new ArrayList<>();
        this.emails = new ArrayList<>();
        this.phoneNumbers = new ArrayList<>();
    }

    // Getters and Setters
    public String getFileName() { return fileName; }
    public void setFileName(String fileName) { this.fileName = fileName; }

    public String getFilePath() { return filePath; }
    public void setFilePath(String filePath) { this.filePath = filePath; }

    public String getRawText() { return rawText; }
    public void setRawText(String rawText) { this.rawText = rawText; }

    public List<String> getExtractedSkills() { return extractedSkills; }
    public void setExtractedSkills(List<String> extractedSkills) { this.extractedSkills = extractedSkills; }
    public void addSkill(String skill) { if(!extractedSkills.contains(skill)) this.extractedSkills.add(skill); }

    public List<String> getMissingSkills() { return missingSkills; }
    public void setMissingSkills(List<String> missingSkills) { this.missingSkills = missingSkills; }

    public List<String> getEducation() { return education; }
    public void setEducation(List<String> education) { this.education = education; }

    public List<String> getExperience() { return experience; }
    public void setExperience(List<String> experience) { this.experience = experience; }

    public List<String> getEmails() { return emails; }
    public void addEmail(String email) { if(!emails.contains(email)) this.emails.add(email); }

    public List<String> getPhoneNumbers() { return phoneNumbers; }
    public void addPhoneNumber(String phone) { if(!phoneNumbers.contains(phone)) this.phoneNumbers.add(phone); }
}
