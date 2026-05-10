package com.resumeanalyzer.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Date;

/**
 * Represents the final analysis and score of a resume against a specific job role.
 */
public class ScoreResult {
    private String jobRole;
    private Date analysisDate;
    
    private int overallScore; // out of 100
    private int atsScore;
    private int technicalScore;
    private int communicationScore;
    private int formattingScore;

    private List<String> aiSuggestions;
    private Resume resume;

    public ScoreResult(Resume resume, String jobRole) {
        this.resume = resume;
        this.jobRole = jobRole;
        this.analysisDate = new Date();
        this.aiSuggestions = new ArrayList<>();
    }

    // Getters and Setters
    public String getJobRole() { return jobRole; }
    public void setJobRole(String jobRole) { this.jobRole = jobRole; }

    public Date getAnalysisDate() { return analysisDate; }
    public void setAnalysisDate(Date analysisDate) { this.analysisDate = analysisDate; }

    public int getOverallScore() { return overallScore; }
    public void setOverallScore(int overallScore) { this.overallScore = overallScore; }

    public int getAtsScore() { return atsScore; }
    public void setAtsScore(int atsScore) { this.atsScore = atsScore; }

    public int getTechnicalScore() { return technicalScore; }
    public void setTechnicalScore(int technicalScore) { this.technicalScore = technicalScore; }

    public int getCommunicationScore() { return communicationScore; }
    public void setCommunicationScore(int communicationScore) { this.communicationScore = communicationScore; }

    public int getFormattingScore() { return formattingScore; }
    public void setFormattingScore(int formattingScore) { this.formattingScore = formattingScore; }

    public List<String> getAiSuggestions() { return aiSuggestions; }
    public void setAiSuggestions(List<String> aiSuggestions) { this.aiSuggestions = aiSuggestions; }
    public void addSuggestion(String suggestion) { this.aiSuggestions.add(suggestion); }

    public Resume getResume() { return resume; }
    public void setResume(Resume resume) { this.resume = resume; }
}
