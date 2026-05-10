package com.resumeanalyzer.parser;

import org.apache.poi.xwpf.extractor.XWPFWordExtractor;
import org.apache.poi.xwpf.usermodel.XWPFDocument;

import java.io.File;
import java.io.FileInputStream;

/**
 * Parses DOCX files to extract raw text using Apache POI.
 */
public class DocxParser implements ResumeParser {

    @Override
    public String parse(File file) throws Exception {
        if (file == null || !file.exists()) {
            throw new IllegalArgumentException("Invalid file provided.");
        }

        try (FileInputStream fis = new FileInputStream(file);
             XWPFDocument document = new XWPFDocument(fis);
             XWPFWordExtractor extractor = new XWPFWordExtractor(document)) {
            
            return extractor.getText();
        }
    }
}
