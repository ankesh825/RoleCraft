package com.resumeanalyzer.ui;

import com.formdev.flatlaf.FlatDarkLaf;
import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;

/**
 * Manages application themes and styling using FlatLaf.
 */
public class ThemeManager {

    /**
     * Initializes the modern dark theme and custom UI properties.
     */
    public static void setupTheme() {
        try {
            // Apply FlatLaf Dark Theme
            UIManager.setLookAndFeel(new FlatDarkLaf());

            // Global UI properties to make it look modern
            UIManager.put("Button.arc", 15);
            UIManager.put("Component.arc", 15);
            UIManager.put("ProgressBar.arc", 15);
            UIManager.put("TextComponent.arc", 15);

            // Custom Colors
            UIManager.put("Panel.background", Constants.BACKGROUND_DARK);
            UIManager.put("Label.foreground", Constants.TEXT_LIGHT);
            
            // Buttons
            UIManager.put("Button.background", Constants.PRIMARY_COLOR);
            UIManager.put("Button.foreground", Color.WHITE);
            UIManager.put("Button.hoverBackground", Constants.PRIMARY_COLOR.brighter());

            // Progress Bar
            UIManager.put("ProgressBar.foreground", Constants.PRIMARY_COLOR);
            UIManager.put("ProgressBar.background", Constants.PANEL_DARK);
            UIManager.put("ProgressBar.selectionForeground", Color.WHITE);
            UIManager.put("ProgressBar.selectionBackground", Color.WHITE);

        } catch (Exception ex) {
            System.err.println("Failed to initialize FlatLaf theme");
            ex.printStackTrace();
        }
    }
}
