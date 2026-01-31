//! Scoring algorithms for evaluation results

use serde::{Deserialize, Serialize};
use anyhow::{Result, anyhow};
use std::collections::HashMap;
use tracing::{info, debug};

/// Scoring result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScoreResult {
    /// Numeric score (0.0 - 1.0)
    pub score: f64,
    /// Binary correctness
    pub correct: bool,
    /// Scoring method used
    pub method: String,
    /// Additional details
    pub details: HashMap<String, serde_json::Value>,
}

/// Scoring configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScoringConfig {
    /// Scoring method
    pub method: ScoringMethod,
    /// Threshold for binary correctness
    pub threshold: f64,
    /// Method-specific parameters
    pub params: HashMap<String, serde_json::Value>,
}

/// Scoring methods
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ScoringMethod {
    /// Exact string matching
    Exact,
    /// Fuzzy string matching
    Fuzzy,
    /// LLM-based judging
    LlmJudge,
    /// Heuristic-based scoring
    Heuristics,
    /// Custom scoring function
    Custom,
}

/// Main scorer
pub struct Scorer {
    exact_scorer: ExactScorer,
    fuzzy_scorer: FuzzyScorer,
    heuristics_scorer: HeuristicsScorer,
}

impl Scorer {
    /// Create a new scorer
    pub fn new() -> Result<Self> {
        Ok(Self {
            exact_scorer: ExactScorer::new(),
            fuzzy_scorer: FuzzyScorer::new(),
            heuristics_scorer: HeuristicsScorer::new(),
        })
    }
    
    /// Score a response against expected answer
    pub async fn score_response(
        &self,
        expected: &str,
        actual: &str,
        config: &serde_json::Value,
    ) -> Result<ScoreResult> {
        let method: ScoringMethod = config
            .get("method")
            .and_then(|m| serde_json::from_value(m.clone()).ok())
            .unwrap_or(ScoringMethod::Exact);
        
        let threshold = config
            .get("threshold")
            .and_then(|t| t.as_f64())
            .unwrap_or(0.8);
        
        let params = config
            .get("params")
            .and_then(|p| p.as_object())
            .map(|o| {
                o.iter()
                    .map(|(k, v)| (k.clone(), v.clone()))
                    .collect()
            })
            .unwrap_or_default();
        
        debug!("Scoring with method: {:?}, threshold: {}", method, threshold);
        
        let result = match method {
            ScoringMethod::Exact => {
                self.exact_scorer.score(expected, actual, &params).await?
            }
            ScoringMethod::Fuzzy => {
                self.fuzzy_scorer.score(expected, actual, &params).await?
            }
            ScoringMethod::LlmJudge => {
                // LLM judge scoring would require additional model client
                // For now, fall back to fuzzy scoring
                info!("LLM judge scoring not yet implemented, falling back to fuzzy");
                self.fuzzy_scorer.score(expected, actual, &params).await?
            }
            ScoringMethod::Heuristics => {
                self.heuristics_scorer.score(expected, actual, &params).await?
            }
            ScoringMethod::Custom => {
                return Err(anyhow!("Custom scoring not yet implemented"));
            }
        };
        
        let correct = result.score >= threshold;
        
        Ok(ScoreResult {
            score: result.score,
            correct,
            method: format!("{:?}", method),
            details: result.details,
        })
    }
}

/// Internal scoring result
struct InternalScoreResult {
    score: f64,
    details: HashMap<String, serde_json::Value>,
}

/// Exact string matching scorer
pub struct ExactScorer {
    case_sensitive: bool,
    strip_whitespace: bool,
    ignore_punctuation: bool,
}

impl ExactScorer {
    pub fn new() -> Self {
        Self {
            case_sensitive: false,
            strip_whitespace: true,
            ignore_punctuation: false,
        }
    }
    
    pub async fn score(
        &self,
        expected: &str,
        actual: &str,
        params: &HashMap<String, serde_json::Value>,
    ) -> Result<InternalScoreResult> {
        let case_sensitive = params
            .get("case_sensitive")
            .and_then(|v| v.as_bool())
            .unwrap_or(self.case_sensitive);
        
        let strip_whitespace = params
            .get("strip_whitespace")
            .and_then(|v| v.as_bool())
            .unwrap_or(self.strip_whitespace);
        
        let ignore_punctuation = params
            .get("ignore_punctuation")
            .and_then(|v| v.as_bool())
            .unwrap_or(self.ignore_punctuation);
        
        let normalized_expected = self.normalize_text(expected, case_sensitive, strip_whitespace, ignore_punctuation);
        let normalized_actual = self.normalize_text(actual, case_sensitive, strip_whitespace, ignore_punctuation);
        
        let score = if normalized_expected == normalized_actual {
            1.0
        } else {
            0.0
        };
        
        let mut details = HashMap::new();
        details.insert("normalized_expected".to_string(), serde_json::Value::String(normalized_expected.clone()));
        details.insert("normalized_actual".to_string(), serde_json::Value::String(normalized_actual.clone()));
        details.insert("exact_match".to_string(), serde_json::Value::Bool(normalized_expected == normalized_actual));
        
        Ok(InternalScoreResult { score, details })
    }
    
    fn normalize_text(&self, text: &str, case_sensitive: bool, strip_whitespace: bool, ignore_punctuation: bool) -> String {
        let mut normalized = text.to_string();
        
        if strip_whitespace {
            normalized = normalized.trim().to_string();
            // Normalize internal whitespace
            normalized = normalized.chars().map(|c| if c.is_whitespace() { ' ' } else { c }).collect();
            normalized = normalized.split_whitespace().collect::<Vec<_>>().join(" ");
        }
        
        if !case_sensitive {
            normalized = normalized.to_lowercase();
        }
        
        if ignore_punctuation {
            normalized = normalized.chars().filter(|c| c.is_alphanumeric() || c.is_whitespace()).collect();
        }
        
        normalized
    }
}

/// Fuzzy string matching scorer
pub struct FuzzyScorer {
    algorithm: FuzzyAlgorithm,
}

impl FuzzyScorer {
    pub fn new() -> Self {
        Self {
            algorithm: FuzzyAlgorithm::Levenshtein,
        }
    }
    
    pub async fn score(
        &self,
        expected: &str,
        actual: &str,
        params: &HashMap<String, serde_json::Value>,
    ) -> Result<InternalScoreResult> {
        let algorithm = params
            .get("algorithm")
            .and_then(|a| a.as_str())
            .and_then(|a| match a {
                "levenshtein" => Some(FuzzyAlgorithm::Levenshtein),
                "jaro" => Some(FuzzyAlgorithm::Jaro),
                "jaro_winkler" => Some(FuzzyAlgorithm::JaroWinkler),
                _ => None,
            })
            .unwrap_or(self.algorithm);
        
        let score = match algorithm {
            FuzzyAlgorithm::Levenshtein => self.levenshtein_similarity(expected, actual),
            FuzzyAlgorithm::Jaro => self.jaro_similarity(expected, actual),
            FuzzyAlgorithm::JaroWinkler => self.jaro_winkler_similarity(expected, actual),
        };
        
        let mut details = HashMap::new();
        details.insert("algorithm".to_string(), serde_json::Value::String(format!("{:?}", algorithm)));
        details.insert("similarity".to_string(), serde_json::Value::Number(serde_json::Number::from_f64(score).unwrap()));
        
        Ok(InternalScoreResult { score, details })
    }
    
    fn levenshtein_similarity(&self, s1: &str, s2: &str) -> f64 {
        let distance = self.levenshtein_distance(s1, s2);
        let max_len = s1.len().max(s2.len());
        
        if max_len == 0 {
            1.0
        } else {
            1.0 - (distance as f64 / max_len as f64)
        }
    }
    
    fn levenshtein_distance(&self, s1: &str, s2: &str) -> usize {
        let chars1: Vec<char> = s1.chars().collect();
        let chars2: Vec<char> = s2.chars().collect();
        let len1 = chars1.len();
        let len2 = chars2.len();
        
        if len1 == 0 {
            return len2;
        }
        if len2 == 0 {
            return len1;
        }
        
        let mut matrix = vec![vec![0; len2 + 1]; len1 + 1];
        
        for i in 0..=len1 {
            matrix[i][0] = i;
        }
        for j in 0..=len2 {
            matrix[0][j] = j;
        }
        
        for i in 1..=len1 {
            for j in 1..=len2 {
                let cost = if chars1[i - 1] == chars2[j - 1] { 0 } else { 1 };
                matrix[i][j] = std::cmp::min(
                    std::cmp::min(
                        matrix[i - 1][j] + 1,      // deletion
                        matrix[i][j - 1] + 1       // insertion
                    ),
                    matrix[i - 1][j - 1] + cost   // substitution
                );
            }
        }
        
        matrix[len1][len2]
    }
    
    fn jaro_similarity(&self, s1: &str, s2: &str) -> f64 {
        if s1 == s2 {
            return 1.0;
        }
        
        let len1 = s1.len();
        let len2 = s2.len();
        
        if len1 == 0 || len2 == 0 {
            return 0.0;
        }
        
        let match_distance = (len1.max(len2) / 2).saturating_sub(1);
        
        let mut s1_matches = vec![false; len1];
        let mut s2_matches = vec![false; len2];
        
        let mut matches = 0;
        let mut transpositions = 0;
        
        // Find matches
        for i in 0..len1 {
            let start = if i >= match_distance { i - match_distance } else { 0 };
            let end = (i + match_distance + 1).min(len2);
            
            for j in start..end {
                if !s2_matches[j] && s1.chars().nth(i) == s2.chars().nth(j) {
                    s1_matches[i] = true;
                    s2_matches[j] = true;
                    matches += 1;
                    break;
                }
            }
        }
        
        if matches == 0 {
            return 0.0;
        }
        
        // Count transpositions
        let mut k = 0;
        for i in 0..len1 {
            if s1_matches[i] {
                while !s2_matches[k] {
                    k += 1;
                }
                if s1.chars().nth(i) != s2.chars().nth(k) {
                    transpositions += 1;
                }
                k += 1;
            }
        }
        
        let jaro = (
            matches as f64 / len1 as f64 +
            matches as f64 / len2 as f64 +
            (matches - transpositions / 2) as f64 / matches as f64
        ) / 3.0;
        
        jaro
    }
    
    fn jaro_winkler_similarity(&self, s1: &str, s2: &str) -> f64 {
        let jaro = self.jaro_similarity(s1, s2);
        
        let prefix_length = s1.chars()
            .zip(s2.chars())
            .take_while(|&(a, b)| a == b)
            .count()
            .min(4);
        
        let jaro_winkler = jaro + (0.1 * prefix_length as f64 * (1.0 - jaro));
        
        jaro_winkler
    }
}

/// Fuzzy matching algorithms
#[derive(Debug, Clone, Copy)]
enum FuzzyAlgorithm {
    Levenshtein,
    Jaro,
    JaroWinkler,
}

/// Heuristic-based scorer
pub struct HeuristicsScorer {
    keywords: Vec<String>,
    weights: HashMap<String, f64>,
}

impl HeuristicsScorer {
    pub fn new() -> Self {
        Self {
            keywords: Vec::new(),
            weights: HashMap::new(),
        }
    }
    
    pub async fn score(
        &self,
        expected: &str,
        actual: &str,
        params: &HashMap<String, serde_json::Value>,
    ) -> Result<InternalScoreResult> {
        let keywords = params
            .get("keywords")
            .and_then(|k| k.as_array())
            .map(|arr| {
                arr.iter()
                    .filter_map(|v| v.as_str())
                    .map(|s| s.to_lowercase())
                    .collect()
            })
            .unwrap_or_else(|| self.extract_keywords(expected));
        
        let weights = params
            .get("weights")
            .and_then(|w| w.as_object())
            .map(|obj| {
                obj.iter()
                    .filter_map(|(k, v)| {
                        v.as_f64().map(|weight| (k.clone(), weight))
                    })
                    .collect()
            })
            .unwrap_or_default();
        
        let mut total_score = 0.0;
        let mut total_weight = 0.0;
        let mut found_keywords = Vec::new();
        
        for keyword in &keywords {
            let weight = weights.get(keyword).copied().unwrap_or(1.0);
            total_weight += weight;
            
            if actual.to_lowercase().contains(keyword) {
                total_score += weight;
                found_keywords.push(keyword.clone());
            }
        }
        
        let score = if total_weight > 0.0 {
            total_score / total_weight
        } else {
            0.0
        };
        
        let mut details = HashMap::new();
        details.insert("keywords".to_string(), serde_json::Value::Array(
            keywords.iter().map(|k| serde_json::Value::String(k.clone())).collect()
        ));
        details.insert("found_keywords".to_string(), serde_json::Value::Array(
            found_keywords.iter().map(|k| serde_json::Value::String(k.clone())).collect()
        ));
        details.insert("keyword_coverage".to_string(), serde_json::Value::Number(
            serde_json::Number::from_f64(score).unwrap()
        ));
        
        Ok(InternalScoreResult { score, details })
    }
    
    fn extract_keywords(&self, text: &str) -> Vec<String> {
        let stop_words = vec![
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "by", "is", "are", "was", "were", "be", "been", "have",
            "has", "had", "do", "does", "did", "will", "would", "could", "should",
        ];
        
        text.to_lowercase()
            .split_whitespace()
            .filter(|word| !stop_words.contains(word) && word.len() > 2)
            .map(|word| word.to_string())
            .collect()
    }
}
