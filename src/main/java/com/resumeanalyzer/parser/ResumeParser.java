package com.resumeanalyzer.parser;

import java.io.File;

/**
 * Interface for parsing text from various resume file formats.
 */
public interface ResumeParser {
    /**
     * Parses the file and extracts all readable text.
     * @param file The file to parse.
     * @return Extracted raw text.
     * @throws Exception If an error occurs during parsing.
     */
    String parse(File file) throws Exception;
}
