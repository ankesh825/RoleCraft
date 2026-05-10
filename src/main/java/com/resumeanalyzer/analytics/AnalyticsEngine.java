package com.resumeanalyzer.analytics;

import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.model.ScoreResult;

/**
 * Orchestrates the full analytics pipeline.
 */
public class AnalyticsEngine {
    
    private final KeywordExtractor keywordExtractor;
    private final SkillMatcher skillMatcher;
    private final ATSScorer atsScorer;
    private final SuggestionsEngine suggestionsEngine;

    public AnalyticsEngine() {
        this.keywordExtractor = new KeywordExtractor();
        this.skillMatcher = new SkillMatcher();
        this.atsScorer = new ATSScorer();
        this.suggestionsEngine = new SuggestionsEngine();
    }

    public ScoreResult analyze(Resume resume, String jobRole) {
        // 1. Extract keywords and basics
        keywordExtractor.extractKeywords(resume);
        
        // 2. Match skills for the selected role
        skillMatcher.matchSkills(resume, jobRole);
        
        // 3. Create Result object and calculate scores
        ScoreResult result = new ScoreResult(resume, jobRole);
        atsScorer.calculateScore(resume, result);
        
        // 4. Generate AI suggestions
        suggestionsEngine.generateSuggestions(result);
        
        return result;
    }
}
