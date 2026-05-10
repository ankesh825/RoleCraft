package com.resumeanalyzer.ui;

import com.resumeanalyzer.model.ScoreResult;
import com.resumeanalyzer.service.ResumeAnalyzer;
import com.resumeanalyzer.storage.ResumeStorage;
import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import javax.swing.filechooser.FileNameExtensionFilter;
import java.awt.*;
import java.io.File;

/**
 * Panel for uploading resumes and selecting job roles.
 */
public class UploadPanel extends JPanel {

    private final MainContainer parentContainer;
    private File selectedFile;
    private JLabel fileLabel;
    private JComboBox<String> roleCombo;

    public UploadPanel(MainContainer parentContainer) {
        this.parentContainer = parentContainer;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBackground(Constants.BACKGROUND_DARK);
        setBorder(BorderFactory.createEmptyBorder(50, 50, 50, 50));

        initUI();
    }

    private void initUI() {
        JLabel title = new JLabel("Upload Resume");
        title.setFont(new Font("Inter", Font.BOLD, 28));
        title.setForeground(Constants.TEXT_LIGHT);
        title.setAlignmentX(Component.CENTER_ALIGNMENT);

        // Upload Area (Mock Drag and Drop visual)
        JPanel dropArea = new JPanel();
        dropArea.setLayout(new BoxLayout(dropArea, BoxLayout.Y_AXIS));
        dropArea.setBackground(Constants.PANEL_DARK);
        dropArea.setBorder(BorderFactory.createDashedBorder(Constants.PRIMARY_COLOR, 2, 5, 2, true));
        dropArea.setMaximumSize(new Dimension(600, 200));

        JLabel iconLabel = new JLabel("📁");
        iconLabel.setFont(new Font("Inter", Font.PLAIN, 48));
        iconLabel.setAlignmentX(Component.CENTER_ALIGNMENT);
        
        fileLabel = new JLabel("Click to browse or drag and drop (PDF, DOCX)");
        fileLabel.setForeground(Constants.TEXT_MUTED);
        fileLabel.setAlignmentX(Component.CENTER_ALIGNMENT);

        JButton browseBtn = new JButton("Browse Files");
        browseBtn.setAlignmentX(Component.CENTER_ALIGNMENT);
        browseBtn.addActionListener(e -> openFileChooser());

        dropArea.add(Box.createRigidArea(new Dimension(0, 30)));
        dropArea.add(iconLabel);
        dropArea.add(Box.createRigidArea(new Dimension(0, 10)));
        dropArea.add(fileLabel);
        dropArea.add(Box.createRigidArea(new Dimension(0, 20)));
        dropArea.add(browseBtn);
        dropArea.add(Box.createRigidArea(new Dimension(0, 30)));

        // Job Role Selection
        JPanel rolePanel = new JPanel();
        rolePanel.setBackground(Constants.BACKGROUND_DARK);
        rolePanel.setMaximumSize(new Dimension(600, 50));
        
        JLabel roleLabel = new JLabel("Target Job Role: ");
        roleLabel.setForeground(Constants.TEXT_LIGHT);
        
        roleCombo = new JComboBox<>(Constants.JOB_ROLES.toArray(new String[0]));
        
        rolePanel.add(roleLabel);
        rolePanel.add(roleCombo);

        // Analyze Button
        JButton analyzeBtn = new JButton("Start AI Analysis");
        analyzeBtn.setAlignmentX(Component.CENTER_ALIGNMENT);
        analyzeBtn.setFont(new Font("Inter", Font.BOLD, 16));
        analyzeBtn.setBackground(Constants.SECONDARY_COLOR);
        analyzeBtn.setForeground(Color.WHITE);
        analyzeBtn.addActionListener(e -> startAnalysis());

        add(title);
        add(Box.createRigidArea(new Dimension(0, 40)));
        add(dropArea);
        add(Box.createRigidArea(new Dimension(0, 30)));
        add(rolePanel);
        add(Box.createRigidArea(new Dimension(0, 40)));
        add(analyzeBtn);
    }

    private void openFileChooser() {
        JFileChooser chooser = new JFileChooser();
        FileNameExtensionFilter filter = new FileNameExtensionFilter("Resumes (PDF, DOCX)", "pdf", "docx");
        chooser.setFileFilter(filter);
        
        int returnVal = chooser.showOpenDialog(this);
        if (returnVal == JFileChooser.APPROVE_OPTION) {
            selectedFile = chooser.getSelectedFile();
            fileLabel.setText("Selected: " + selectedFile.getName());
            fileLabel.setForeground(Constants.SECONDARY_COLOR);
        }
    }

    private void startAnalysis() {
        if (selectedFile == null) {
            JOptionPane.showMessageDialog(this, "Please select a file first.", "Error", JOptionPane.ERROR_MESSAGE);
            return;
        }

        String role = (String) roleCombo.getSelectedItem();
        
        // Show Loading (Mock by just doing it on a separate thread)
        fileLabel.setText("Analyzing...");
        
        SwingWorker<ScoreResult, Void> worker = new SwingWorker<>() {
            @Override
            protected ScoreResult doInBackground() throws Exception {
                ResumeAnalyzer analyzer = new ResumeAnalyzer();
                return analyzer.analyzeResume(selectedFile, role);
            }

            @Override
            protected void done() {
                try {
                    ScoreResult result = get();
                    // Save to history
                    new ResumeStorage().saveResult(result);
                    // Transition to Analysis Panel
                    AnalysisPanel analysisPanel = new AnalysisPanel(result);
                    parentContainer.showPanel(analysisPanel, "Analysis");
                } catch (Exception ex) {
                    JOptionPane.showMessageDialog(UploadPanel.this, "Analysis failed: " + ex.getMessage(), "Error", JOptionPane.ERROR_MESSAGE);
                    fileLabel.setText("Analysis failed.");
                }
            }
        };
        worker.execute();
    }
}
