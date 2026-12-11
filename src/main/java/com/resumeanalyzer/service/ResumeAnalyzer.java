package com.resumeanalyzer.service;

import com.resumeanalyzer.analytics.AnalyticsEngine;
import com.resumeanalyzer.model.Resume;
import com.resumeanalyzer.model.ScoreResult;
import com.resumeanalyzer.parser.DocxParser;
import com.resumeanalyzer.parser.PDFParser;
import com.resumeanalyzer.parser.ResumeParser;
import com.resumeanalyzer.utils.FileUtils;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/**
 * Service facade that orchestrates the entire resume analysis process.
 */
public class ResumeAnalyzer {

    private static final long MAX_FILE_SIZE_BYTES = 5L * 1024L * 1024L;
    private final AnalyticsEngine analyticsEngine;

    public ResumeAnalyzer() {
        this.analyticsEngine = new AnalyticsEngine();
    }

    /**
     * Parses the file and runs full analysis based on the job role.
     * @param file The resume file (PDF/DOCX/TXT)
     * @param jobRole The target job role
     * @return ScoreResult containing all metrics
     * @throws Exception If parsing or reading fails
     */
    public ScoreResult analyzeResume(File file, String jobRole) throws Exception {
        if (!FileUtils.isValidFile(file)) {
            throw new IllegalArgumentException("File is empty or invalid.");
        }
        if (file.length() > MAX_FILE_SIZE_BYTES) {
            throw new IllegalArgumentException("File exceeds maximum allowed size of 5 MB.");
        }

        // 1. Choose Parser
        ResumeParser parser = getParserForFile(file);
        
        // 2. Parse Text
        String rawText = parser.parse(file);
        
        // 3. Build Resume Model
        Resume resume = new Resume(file.getName(), file.getAbsolutePath());
        resume.setRawText(rawText);

        // 4. Run Analytics Engine
        return analyticsEngine.analyze(resume, jobRole);
    }

    private ResumeParser getParserForFile(File file) {
        String ext = FileUtils.getFileExtension(file);
        if ("pdf".equals(ext)) {
            return new PDFParser();
        } else if ("docx".equals(ext)) {
            return new DocxParser();
        } else if ("txt".equals(ext)) {
            return f -> Files.readString(f.toPath(), StandardCharsets.UTF_8);
        } else {
            throw new IllegalArgumentException("Unsupported file type: " + ext);
        }
    }
}
