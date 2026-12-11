package com.resumeanalyzer.storage;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.reflect.TypeToken;
import com.resumeanalyzer.model.ScoreResult;

import java.io.*;
import java.lang.reflect.Type;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/**
 * Handles saving and loading analysis history using JSON.
 */
public class ResumeStorage {

    private static final String HISTORY_FILE = "resume_history.json";
    private final Gson gson;

    public ResumeStorage() {
        this.gson = new GsonBuilder().setPrettyPrinting().create();
    }

    /**
     * Saves a new score result to the history file.
     * @param result The result to save.
     */
    public synchronized void saveResult(ScoreResult result) {
        List<ScoreResult> history = loadHistory();
        history.add(result);
        
        try (Writer writer = new OutputStreamWriter(new FileOutputStream(HISTORY_FILE), StandardCharsets.UTF_8)) {
            gson.toJson(history, writer);
        } catch (IOException e) {
            System.err.println("Failed to save history: " + e.getMessage());
        }
    }

    /**
     * Loads the entire analysis history.
     * @return List of past score results.
     */
    public synchronized List<ScoreResult> loadHistory() {
        File file = new File(HISTORY_FILE);
        if (!file.exists()) {
            return new ArrayList<>();
        }

        try (Reader reader = new InputStreamReader(new FileInputStream(file), StandardCharsets.UTF_8)) {
            Type listType = new TypeToken<ArrayList<ScoreResult>>(){}.getType();
            List<ScoreResult> history = gson.fromJson(reader, listType);
            if (history == null) return new ArrayList<>();
            return history;
        } catch (IOException e) {
            System.err.println("Failed to load history: " + e.getMessage());
            return new ArrayList<>();
        }
    }
}
