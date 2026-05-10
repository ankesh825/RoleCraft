package com.resumeanalyzer.ui;

import com.resumeanalyzer.model.ScoreResult;
import com.resumeanalyzer.service.ExportService;
import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;
import java.io.File;

/**
 * Displays the results of the resume analysis.
 */
public class AnalysisPanel extends JPanel {

    private final ScoreResult result;

    public AnalysisPanel(ScoreResult result) {
        this.result = result;
        setLayout(new BorderLayout());
        setBackground(Constants.BACKGROUND_DARK);
        setBorder(BorderFactory.createEmptyBorder(20, 20, 20, 20));

        initUI();
    }

    private void initUI() {
        // Top Header
        JPanel header = new JPanel(new BorderLayout());
        header.setBackground(Constants.BACKGROUND_DARK);
        
        JLabel title = new JLabel("Analysis Report: " + result.getResume().getFileName());
        title.setFont(new Font("Inter", Font.BOLD, 24));
        title.setForeground(Constants.TEXT_LIGHT);
        
        JLabel subtitle = new JLabel("Target Role: " + result.getJobRole());
        subtitle.setFont(new Font("Inter", Font.PLAIN, 16));
        subtitle.setForeground(Constants.TEXT_MUTED);

        JButton exportBtn = new JButton("Export Report");
        exportBtn.setBackground(Constants.PRIMARY_COLOR);
        exportBtn.setForeground(Color.WHITE);
        exportBtn.addActionListener(e -> exportReport());

        JPanel titlePanel = new JPanel(new GridLayout(2, 1));
        titlePanel.setBackground(Constants.BACKGROUND_DARK);
        titlePanel.add(title);
        titlePanel.add(subtitle);

        header.add(titlePanel, BorderLayout.WEST);
        header.add(exportBtn, BorderLayout.EAST);
        add(header, BorderLayout.NORTH);

        // Center Content - Split into Visuals (Meters) and Data (Lists)
        JPanel centerPanel = new JPanel(new BorderLayout(20, 20));
        centerPanel.setBackground(Constants.BACKGROUND_DARK);
        centerPanel.setBorder(BorderFactory.createEmptyBorder(20, 0, 0, 0));

        // Meters
        JPanel metersPanel = new JPanel(new FlowLayout(FlowLayout.CENTER, 30, 10));
        metersPanel.setBackground(Constants.BACKGROUND_DARK);
        metersPanel.add(new ChartsPanel("Overall Score", result.getOverallScore()));
        metersPanel.add(new ChartsPanel("ATS Match", result.getAtsScore()));
        metersPanel.add(new ChartsPanel("Tech Skills", result.getTechnicalScore()));
        metersPanel.add(new ChartsPanel("Formatting", result.getFormattingScore()));
        
        centerPanel.add(metersPanel, BorderLayout.NORTH);

        // Feedback / AI Suggestions
        JPanel feedbackPanel = new JPanel(new GridLayout(1, 2, 20, 0));
        feedbackPanel.setBackground(Constants.BACKGROUND_DARK);

        // Skills Box
        JPanel skillsBox = createContentBox("Extracted & Missing Skills");
        JTextArea skillsArea = createTextArea();
        skillsArea.append("✅ FOUND SKILLS:\n");
        skillsArea.append(String.join(", ", result.getResume().getExtractedSkills()) + "\n\n");
        skillsArea.append("❌ MISSING SKILLS:\n");
        skillsArea.append(String.join(", ", result.getResume().getMissingSkills()));
        skillsBox.add(new JScrollPane(skillsArea), BorderLayout.CENTER);
        
        // AI Suggestions Box
        JPanel aiBox = createContentBox("✨ AI Suggestions");
        JTextArea aiArea = createTextArea();
        for (String suggestion : result.getAiSuggestions()) {
            aiArea.append("• " + suggestion + "\n\n");
        }
        aiBox.add(new JScrollPane(aiArea), BorderLayout.CENTER);

        feedbackPanel.add(skillsBox);
        feedbackPanel.add(aiBox);

        centerPanel.add(feedbackPanel, BorderLayout.CENTER);
        add(centerPanel, BorderLayout.CENTER);
    }

    private JPanel createContentBox(String title) {
        JPanel panel = new JPanel(new BorderLayout());
        panel.setBackground(Constants.PANEL_DARK);
        panel.setBorder(BorderFactory.createCompoundBorder(
            BorderFactory.createLineBorder(Constants.BACKGROUND_DARK, 2),
            BorderFactory.createEmptyBorder(15, 15, 15, 15)
        ));
        
        JLabel lbl = new JLabel(title);
        lbl.setFont(new Font("Inter", Font.BOLD, 16));
        lbl.setForeground(Constants.TEXT_LIGHT);
        lbl.setBorder(BorderFactory.createEmptyBorder(0, 0, 10, 0));
        
        panel.add(lbl, BorderLayout.NORTH);
        return panel;
    }

    private JTextArea createTextArea() {
        JTextArea area = new JTextArea();
        area.setEditable(false);
        area.setLineWrap(true);
        area.setWrapStyleWord(true);
        area.setBackground(Constants.PANEL_DARK);
        area.setForeground(Constants.TEXT_MUTED);
        area.setFont(new Font("Inter", Font.PLAIN, 14));
        return area;
    }

    private void exportReport() {
        JFileChooser chooser = new JFileChooser();
        chooser.setSelectedFile(new File(result.getResume().getFileName() + "_Report.txt"));
        int ret = chooser.showSaveDialog(this);
        if (ret == JFileChooser.APPROVE_OPTION) {
            try {
                new ExportService().exportToText(result, chooser.getSelectedFile());
                JOptionPane.showMessageDialog(this, "Report exported successfully!", "Success", JOptionPane.INFORMATION_MESSAGE);
            } catch (Exception ex) {
                JOptionPane.showMessageDialog(this, "Failed to export: " + ex.getMessage(), "Error", JOptionPane.ERROR_MESSAGE);
            }
        }
    }
}
