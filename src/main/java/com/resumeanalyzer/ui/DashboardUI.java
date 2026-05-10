package com.resumeanalyzer.ui;

import com.resumeanalyzer.model.ScoreResult;
import com.resumeanalyzer.storage.ResumeStorage;
import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;
import java.util.List;

/**
 * Dashboard panel showing analysis statistics.
 */
public class DashboardUI extends JPanel {

    public DashboardUI() {
        setLayout(new BorderLayout());
        setBackground(Constants.BACKGROUND_DARK);
        setBorder(BorderFactory.createEmptyBorder(30, 30, 30, 30));

        initUI();
    }

    private void initUI() {
        // Header
        JLabel headerLabel = new JLabel("Dashboard Overview");
        headerLabel.setFont(new Font("Inter", Font.BOLD, 28));
        headerLabel.setForeground(Constants.TEXT_LIGHT);
        add(headerLabel, BorderLayout.NORTH);

        // Fetch data
        ResumeStorage storage = new ResumeStorage();
        List<ScoreResult> history = storage.loadHistory();
        
        int totalResumes = history.size();
        int avgAts = 0;
        if (totalResumes > 0) {
            avgAts = history.stream().mapToInt(ScoreResult::getAtsScore).sum() / totalResumes;
        }

        // Cards Panel
        JPanel cardsPanel = new JPanel(new GridLayout(1, 3, 20, 0));
        cardsPanel.setBackground(Constants.BACKGROUND_DARK);
        cardsPanel.setBorder(BorderFactory.createEmptyBorder(30, 0, 30, 0));

        cardsPanel.add(createCard("Total Analyzed", String.valueOf(totalResumes), Constants.PRIMARY_COLOR));
        cardsPanel.add(createCard("Average ATS Score", avgAts + "%", Constants.SCORE_GOOD));
        cardsPanel.add(createCard("System Status", "Online", Constants.SCORE_EXCELLENT));

        add(cardsPanel, BorderLayout.CENTER);
        
        // Recent History Placeholder (Bottom)
        JPanel bottomPanel = new JPanel(new BorderLayout());
        bottomPanel.setBackground(Constants.PANEL_DARK);
        bottomPanel.setBorder(BorderFactory.createEmptyBorder(20, 20, 20, 20));
        
        JLabel historyLabel = new JLabel("Recent Activity");
        historyLabel.setFont(new Font("Inter", Font.BOLD, 18));
        historyLabel.setForeground(Constants.TEXT_LIGHT);
        bottomPanel.add(historyLabel, BorderLayout.NORTH);
        
        JTextArea historyList = new JTextArea();
        historyList.setEditable(false);
        historyList.setBackground(Constants.PANEL_DARK);
        historyList.setForeground(Constants.TEXT_MUTED);
        
        if (history.isEmpty()) {
            historyList.setText("No recent activity found. Upload a resume to get started.");
        } else {
            StringBuilder sb = new StringBuilder();
            for (int i = history.size() - 1; i >= Math.max(0, history.size() - 5); i--) {
                ScoreResult r = history.get(i);
                sb.append("• Analyzed: ").append(r.getResume().getFileName())
                  .append(" | Role: ").append(r.getJobRole())
                  .append(" | Score: ").append(r.getOverallScore()).append("\n");
            }
            historyList.setText(sb.toString());
        }
        
        bottomPanel.add(historyList, BorderLayout.CENTER);
        add(bottomPanel, BorderLayout.SOUTH);
    }

    private JPanel createCard(String title, String value, Color color) {
        JPanel card = new JPanel();
        card.setLayout(new BoxLayout(card, BoxLayout.Y_AXIS));
        card.setBackground(Constants.PANEL_DARK);
        card.setBorder(BorderFactory.createCompoundBorder(
            BorderFactory.createLineBorder(Constants.BACKGROUND_DARK, 2),
            BorderFactory.createEmptyBorder(20, 20, 20, 20)
        ));

        JLabel titleLbl = new JLabel(title);
        titleLbl.setFont(new Font("Inter", Font.PLAIN, 14));
        titleLbl.setForeground(Constants.TEXT_MUTED);
        titleLbl.setAlignmentX(Component.CENTER_ALIGNMENT);

        JLabel valLbl = new JLabel(value);
        valLbl.setFont(new Font("Inter", Font.BOLD, 32));
        valLbl.setForeground(color);
        valLbl.setAlignmentX(Component.CENTER_ALIGNMENT);

        card.add(titleLbl);
        card.add(Box.createRigidArea(new Dimension(0, 10)));
        card.add(valLbl);

        return card;
    }
}
