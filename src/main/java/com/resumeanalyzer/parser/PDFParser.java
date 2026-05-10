package com.resumeanalyzer.parser;

import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.text.PDFTextStripper;

import java.io.File;
import java.io.IOException;

/**
 * Parses PDF files to extract raw text using Apache PDFBox.
 */
public class PDFParser implements ResumeParser {

    @Override
    public String parse(File file) throws Exception {
        if (file == null || !file.exists()) {
            throw new IllegalArgumentException("Invalid file provided.");
        }

        try (PDDocument document = PDDocument.load(file)) {
            if (document.isEncrypted()) {
                throw new IOException("Cannot parse an encrypted PDF document.");
            }
            PDFTextStripper textStripper = new PDFTextStripper();
            return textStripper.getText(document);
        }
    }
}
