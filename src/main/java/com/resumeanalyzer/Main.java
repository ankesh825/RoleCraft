package com.resumeanalyzer;

import com.resumeanalyzer.ui.LoginUI;
import com.resumeanalyzer.ui.ThemeManager;

import javax.swing.*;

/**
 * Main Entry Point for AI Resume Analyzer.
 */
public class Main {
    public static void main(String[] args) {
        // Setup FlatLaf modern theme before initializing UI
        ThemeManager.setupTheme();

        // Launch the application on the Event Dispatch Thread
        SwingUtilities.invokeLater(() -> {
            LoginUI loginUI = new LoginUI();
            loginUI.setVisible(true);
        });
    }
}
