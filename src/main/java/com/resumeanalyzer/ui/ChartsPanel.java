package com.resumeanalyzer.ui;

import com.resumeanalyzer.utils.Constants;

import javax.swing.*;
import java.awt.*;
import java.awt.geom.Arc2D;

/**
 * Custom UI component to draw a circular score meter.
 */
public class ChartsPanel extends JPanel {

    private final int score;
    private final String title;
    private final Color color;

    public ChartsPanel(String title, int score) {
        this.title = title;
        this.score = score;
        
        if (score >= 80) this.color = Constants.SCORE_EXCELLENT;
        else if (score >= 60) this.color = Constants.SCORE_GOOD;
        else this.color = Constants.SCORE_POOR;

        setBackground(Constants.PANEL_DARK);
        setPreferredSize(new Dimension(150, 180));
    }

    @Override
    protected void paintComponent(Graphics g) {
        super.paintComponent(g);
        Graphics2D g2 = (Graphics2D) g;
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);

        int size = 100;
        int x = (getWidth() - size) / 2;
        int y = 30;

        // Draw background circle
        g2.setColor(Constants.BACKGROUND_DARK);
        g2.setStroke(new BasicStroke(10, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        g2.drawOval(x, y, size, size);

        // Draw progress arc
        g2.setColor(color);
        int angle = (int) ((score / 100.0) * 360);
        g2.draw(new Arc2D.Double(x, y, size, size, 90, -angle, Arc2D.OPEN));

        // Draw score text
        g2.setFont(new Font("Inter", Font.BOLD, 24));
        String scoreText = score + "%";
        FontMetrics fm = g2.getFontMetrics();
        int textX = x + (size - fm.stringWidth(scoreText)) / 2;
        int textY = y + ((size - fm.getHeight()) / 2) + fm.getAscent();
        g2.drawString(scoreText, textX, textY);

        // Draw title text
        g2.setFont(new Font("Inter", Font.PLAIN, 12));
        g2.setColor(Constants.TEXT_MUTED);
        fm = g2.getFontMetrics();
        int titleX = (getWidth() - fm.stringWidth(title)) / 2;
        g2.drawString(title, titleX, y + size + 25);
    }
}
