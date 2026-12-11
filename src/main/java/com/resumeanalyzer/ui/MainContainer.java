package com.resumeanalyzer.ui;

import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;

/**
 * The main container window that holds the sidebar and content panels.
 */
public class MainContainer extends JFrame {

    private JPanel contentPanel;
    private CardLayout cardLayout;

    public MainContainer() {
        setTitle(Constants.APP_NAME);
        setSize(1000, 700);
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setLocationRelativeTo(null);
        setMinimumSize(new Dimension(800, 600));

        initUI();
    }

    private void initUI() {
        setLayout(new BorderLayout());

        // Sidebar
        JPanel sidebar = new JPanel();
        sidebar.setLayout(new BoxLayout(sidebar, BoxLayout.Y_AXIS));
        sidebar.setBackground(Constants.PANEL_DARK);
        sidebar.setPreferredSize(new Dimension(200, getHeight()));
        sidebar.setBorder(BorderFactory.createEmptyBorder(20, 10, 20, 10));

        JLabel logo = new JLabel("Resume AI");
        logo.setFont(new Font("Inter", Font.BOLD, 20));
        logo.setForeground(Constants.PRIMARY_COLOR);
        logo.setAlignmentX(Component.CENTER_ALIGNMENT);

        JButton dashBtn = createNavButton("Dashboard");
        JButton uploadBtn = createNavButton("Upload Resume");

        sidebar.add(logo);
        sidebar.add(Box.createRigidArea(new Dimension(0, 40)));
        sidebar.add(dashBtn);
        sidebar.add(Box.createRigidArea(new Dimension(0, 10)));
        sidebar.add(uploadBtn);
        sidebar.add(Box.createVerticalGlue());

        // Content Area (CardLayout for swapping panels)
        cardLayout = new CardLayout();
        contentPanel = new JPanel(cardLayout);
        contentPanel.setBackground(Constants.BACKGROUND_DARK);

        // Initialize panels
        DashboardUI dashboard = new DashboardUI();
        UploadPanel uploadPanel = new UploadPanel(this);

        contentPanel.add(dashboard, "Dashboard");
        contentPanel.add(uploadPanel, "Upload");

        // Nav actions
        dashBtn.addActionListener(e -> {
            contentPanel.add(new DashboardUI(), "Dashboard");
            cardLayout.show(contentPanel, "Dashboard");
        });
        uploadBtn.addActionListener(e -> cardLayout.show(contentPanel, "Upload"));

        add(sidebar, BorderLayout.WEST);
        add(contentPanel, BorderLayout.CENTER);
    }

    private JButton createNavButton(String text) {
        JButton btn = new JButton(text);
        btn.setMaximumSize(new Dimension(180, 40));
        btn.setAlignmentX(Component.CENTER_ALIGNMENT);
        btn.setFocusPainted(false);
        btn.setCursor(new Cursor(Cursor.HAND_CURSOR));
        return btn;
    }

    /**
     * Shows a specific panel dynamically (e.g., AnalysisPanel after upload).
     * @param panel The panel to show.
     * @param name The reference name.
     */
    public void showPanel(JPanel panel, String name) {
        contentPanel.add(panel, name);
        cardLayout.show(contentPanel, name);
    }
}
