package com.resumeanalyzer.ui;

import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;
import java.awt.event.ActionEvent;

/**
 * Login screen for the application.
 */
public class LoginUI extends JFrame {

    public LoginUI() {
        setTitle(Constants.APP_NAME + " - Login");
        setSize(400, 500);
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setLocationRelativeTo(null); // Center on screen
        setResizable(false);

        initUI();
    }

    private void initUI() {
        JPanel mainPanel = new JPanel();
        mainPanel.setLayout(new BoxLayout(mainPanel, BoxLayout.Y_AXIS));
        mainPanel.setBorder(BorderFactory.createEmptyBorder(40, 40, 40, 40));
        mainPanel.setBackground(Constants.BACKGROUND_DARK);

        // Logo / Title
        JLabel titleLabel = new JLabel("AI Resume Analyzer");
        titleLabel.setFont(new Font("Inter", Font.BOLD, 24));
        titleLabel.setForeground(Constants.PRIMARY_COLOR);
        titleLabel.setAlignmentX(Component.CENTER_ALIGNMENT);
        
        JLabel subtitleLabel = new JLabel("Sign in to continue");
        subtitleLabel.setFont(new Font("Inter", Font.PLAIN, 14));
        subtitleLabel.setForeground(Constants.TEXT_MUTED);
        subtitleLabel.setAlignmentX(Component.CENTER_ALIGNMENT);

        // Inputs
        JTextField userField = new JTextField(20);
        userField.setMaximumSize(new Dimension(Integer.MAX_VALUE, 40));
        userField.putClientProperty("JTextField.placeholderText", "Username");

        JPasswordField passField = new JPasswordField(20);
        passField.setMaximumSize(new Dimension(Integer.MAX_VALUE, 40));
        passField.putClientProperty("JTextField.placeholderText", "Password");

        // Options
        JCheckBox rememberBox = new JCheckBox("Remember me");
        rememberBox.setBackground(Constants.BACKGROUND_DARK);
        rememberBox.setForeground(Constants.TEXT_MUTED);
        rememberBox.setAlignmentX(Component.CENTER_ALIGNMENT);

        // Button
        JButton loginBtn = new JButton("Login");
        loginBtn.setMaximumSize(new Dimension(Integer.MAX_VALUE, 40));
        loginBtn.setAlignmentX(Component.CENTER_ALIGNMENT);
        loginBtn.setCursor(new Cursor(Cursor.HAND_CURSOR));
        
        loginBtn.addActionListener(this::handleLogin);

        // Assembly
        mainPanel.add(Box.createVerticalGlue());
        mainPanel.add(titleLabel);
        mainPanel.add(Box.createRigidArea(new Dimension(0, 10)));
        mainPanel.add(subtitleLabel);
        mainPanel.add(Box.createRigidArea(new Dimension(0, 40)));
        mainPanel.add(userField);
        mainPanel.add(Box.createRigidArea(new Dimension(0, 15)));
        mainPanel.add(passField);
        mainPanel.add(Box.createRigidArea(new Dimension(0, 15)));
        mainPanel.add(rememberBox);
        mainPanel.add(Box.createRigidArea(new Dimension(0, 30)));
        mainPanel.add(loginBtn);
        mainPanel.add(Box.createVerticalGlue());

        add(mainPanel);
    }

    private void handleLogin(ActionEvent e) {
        // Mock authentication
        this.dispose();
        // Open main dashboard container
        SwingUtilities.invokeLater(() -> {
            MainContainer container = new MainContainer();
            container.setVisible(true);
        });
    }
}
