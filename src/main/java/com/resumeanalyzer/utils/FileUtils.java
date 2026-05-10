package com.resumeanalyzer.utils;

import java.io.File;

/**
 * Utility class for common file operations.
 */
public class FileUtils {

    /**
     * Extracts the file extension from a file name.
     * @param file The file
     * @return The extension (e.g., "pdf", "docx") or empty string if none.
     */
    public static String getFileExtension(File file) {
        String name = file.getName();
        int lastIndexOf = name.lastIndexOf(".");
        if (lastIndexOf == -1) {
            return ""; // empty extension
        }
        return name.substring(lastIndexOf + 1).toLowerCase();
    }

    /**
     * Validates if the file is of a supported type.
     * @param file The file to check.
     * @return true if supported, false otherwise.
     */
    public static boolean isSupportedFile(File file) {
        String ext = getFileExtension(file);
        return ext.equals("pdf") || ext.equals("docx") || ext.equals("txt");
    }

    /**
     * Checks if a file exists and is not empty.
     * @param file The file to check.
     * @return true if valid.
     */
    public static boolean isValidFile(File file) {
        return file != null && file.exists() && file.isFile() && file.length() > 0;
    }
}
