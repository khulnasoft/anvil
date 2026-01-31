//! High-performance caching system

use std::path::{Path, PathBuf};
use std::sync::Arc;
use tokio::sync::RwLock;
use serde::{Deserialize, Serialize};
use anyhow::{Result, anyhow};
use tracing::{debug, warn};
use dashmap::DashMap;

/// Cache configuration
#[derive(Debug, Clone)]
pub struct CacheConfig {
    /// Cache directory
    pub cache_dir: PathBuf,
    /// Maximum cache size in bytes
    pub max_size_bytes: u64,
    /// Time-to-live for cache entries in seconds
    pub ttl_seconds: u64,
    /// Whether to enable compression
    pub enable_compression: bool,
}

impl Default for CacheConfig {
    fn default() -> Self {
        Self {
            cache_dir: PathBuf::from("./cache"),
            max_size_bytes: 1024 * 1024 * 1024, // 1GB
            ttl_seconds: 24 * 60 * 60, // 24 hours
            enable_compression: true,
        }
    }
}

/// Cache entry metadata
#[derive(Debug, Clone, Serialize, Deserialize)]
struct CacheEntry {
    /// Serialized data
    data: Vec<u8>,
    /// Creation timestamp
    created_at: u64,
    /// Last access timestamp
    last_accessed: u64,
    /// Entry size in bytes
    size: u64,
    /// Number of accesses
    access_count: u64,
}

/// High-performance cache manager
pub struct CacheManager {
    config: CacheConfig,
    memory_cache: Arc<DashMap<String, CacheEntry>>,
    disk_cache_dir: PathBuf,
    current_size: Arc<RwLock<u64>>,
}

impl CacheManager {
    /// Create a new cache manager
    pub fn new<P: AsRef<Path>>(cache_dir: P) -> Result<Self> {
        let config = CacheConfig {
            cache_dir: cache_dir.as_ref().to_path_buf(),
            ..Default::default()
        };
        
        Self::with_config(config)
    }
    
    /// Create a new cache manager with custom configuration
    pub fn with_config(config: CacheConfig) -> Result<Self> {
        // Create cache directory
        std::fs::create_dir_all(&config.cache_dir)?;
        
        let disk_cache_dir = config.cache_dir.join("disk");
        std::fs::create_dir_all(&disk_cache_dir)?;
        
        Ok(Self {
            disk_cache_dir,
            memory_cache: Arc::new(DashMap::new()),
            current_size: Arc::new(RwLock::new(0)),
            config,
        })
    }
    
    /// Get a value from cache
    pub async fn get<T>(&self, key: &str) -> Result<Option<T>>
    where
        T: for<'de> Deserialize<'de> + Send + Sync,
    {
        debug!("Getting cache key: {}", key);
        
        // Try memory cache first
        if let Some(entry) = self.memory_cache.get(key) {
            let mut entry_mut = entry.clone();
            entry_mut.last_accessed = self.current_timestamp();
            entry_mut.access_count += 1;
            
            // Update the entry
            self.memory_cache.insert(key.to_string(), entry_mut.clone());
            
            // Deserialize and return
            let value: T = bincode::deserialize(&entry_mut.data)?;
            return Ok(Some(value));
        }
        
        // Try disk cache
        let disk_path = self.get_disk_path(key);
        if disk_path.exists() {
            match self.load_from_disk(&disk_path).await {
                Ok(entry) => {
                    // Check if entry is expired
                    if self.is_expired(&entry) {
                        debug!("Cache entry expired for key: {}", key);
                        let _ = tokio::fs::remove_file(&disk_path).await;
                        return Ok(None);
                    }
                    
                    // Move to memory cache
                    self.memory_cache.insert(key.to_string(), entry.clone());
                    
                    // Deserialize and return
                    let value: T = bincode::deserialize(&entry.data)?;
                    return Ok(Some(value));
                }
                Err(e) => {
                    warn!("Failed to load from disk cache for key {}: {}", key, e);
                    // Remove corrupted file
                    let _ = tokio::fs::remove_file(&disk_path).await;
                }
            }
        }
        
        Ok(None)
    }
    
    /// Set a value in cache
    pub async fn set<T>(&self, key: &str, value: &T) -> Result<()>
    where
        T: Serialize + Send + Sync,
    {
        debug!("Setting cache key: {}", key);
        
        // Serialize the value
        let data = if self.config.enable_compression {
            // Use compression for large values
            let serialized = bincode::serialize(value)?;
            self.compress(&serialized)?
        } else {
            bincode::serialize(value)?
        };
        
        let size = data.len() as u64;
        let current_time = self.current_timestamp();
        
        let entry = CacheEntry {
            data,
            created_at: current_time,
            last_accessed: current_time,
            size,
            access_count: 1,
        };
        
        // Check if we need to evict entries
        self.ensure_capacity(size).await?;
        
        // Store in memory cache
        self.memory_cache.insert(key.to_string(), entry.clone());
        
        // Also store on disk for persistence
        let disk_path = self.get_disk_path(key);
        self.save_to_disk(&disk_path, &entry).await?;
        
        // Update current size
        *self.current_size.write().await += size;
        
        Ok(())
    }
    
    /// Delete a value from cache
    pub async fn delete(&self, key: &str) -> Result<()> {
        debug!("Deleting cache key: {}", key);
        
        // Remove from memory cache
        if let Some((_, entry)) = self.memory_cache.remove(key) {
            *self.current_size.write().await -= entry.size;
        }
        
        // Remove from disk cache
        let disk_path = self.get_disk_path(key);
        if disk_path.exists() {
            tokio::fs::remove_file(&disk_path).await?;
        }
        
        Ok(())
    }
    
    /// Clear all cache entries
    pub async fn clear(&self) -> Result<()> {
        debug!("Clearing cache");
        
        // Clear memory cache
        self.memory_cache.clear();
        *self.current_size.write().await = 0;
        
        // Clear disk cache
        let mut entries = tokio::fs::read_dir(&self.disk_cache_dir).await?;
        while let Some(entry) = entries.next_entry().await? {
            if entry.path().is_file() {
                let _ = tokio::fs::remove_file(entry.path()).await;
            }
        }
        
        Ok(())
    }
    
    /// Get cache statistics
    pub async fn stats(&self) -> CacheStats {
        let memory_entries = self.memory_cache.len();
        let current_size = *self.current_size.read().await;
        
        // Count disk entries
        let mut disk_entries = 0;
        if let Ok(mut entries) = tokio::fs::read_dir(&self.disk_cache_dir).await {
            while let Some(entry) = entries.next_entry().await {
                if entry.path().is_file() {
                    disk_entries += 1;
                }
            }
        }
        
        CacheStats {
            memory_entries,
            disk_entries,
            current_size_bytes: current_size,
            max_size_bytes: self.config.max_size_bytes,
            hit_rate: 0.0, // Would need to track hits/misses
        }
    }
    
    /// Ensure cache has enough capacity
    async fn ensure_capacity(&self, required_size: u64) -> Result<()> {
        let current_size = *self.current_size.read().await;
        
        if current_size + required_size <= self.config.max_size_bytes {
            return Ok(());
        }
        
        debug!("Cache eviction required. Current: {}, Required: {}, Max: {}", 
               current_size, required_size, self.config.max_size_bytes);
        
        // Collect entries for eviction (LRU based on last_accessed)
        let mut entries: Vec<(String, CacheEntry)> = self.memory_cache
            .iter()
            .map(|entry| (entry.key().clone(), entry.value().clone()))
            .collect();
        
        // Sort by last accessed time (oldest first)
        entries.sort_by_key(|(_, entry)| entry.last_accessed);
        
        let mut freed_space = 0u64;
        let target_size = self.config.max_size_bytes * 80 / 100; // Target 80% of max size
        
        for (key, entry) in entries {
            if current_size - freed_space + required_size <= target_size {
                break;
            }
            
            // Remove from memory cache
            self.memory_cache.remove(&key);
            
            // Remove from disk cache
            let disk_path = self.get_disk_path(&key);
            if disk_path.exists() {
                let _ = tokio::fs::remove_file(&disk_path).await;
            }
            
            freed_space += entry.size;
        }
        
        *self.current_size.write().await -= freed_space;
        
        debug!("Evicted {} bytes from cache", freed_space);
        
        Ok(())
    }
    
    /// Check if an entry is expired
    fn is_expired(&self, entry: &CacheEntry) -> bool {
        let current_time = self.current_timestamp();
        current_time - entry.created_at > self.config.ttl_seconds
    }
    
    /// Get disk path for a cache key
    fn get_disk_path(&self, key: &str) -> PathBuf {
        use std::collections::hash_map::DefaultHasher;
        use std::hash::{Hash, Hasher};
        
        let mut hasher = DefaultHasher::new();
        key.hash(&mut hasher);
        let hash = hasher.finish();
        
        self.disk_cache_dir.join(format!("{:016x}.cache", hash))
    }
    
    /// Load entry from disk
    async fn load_from_disk(&self, path: &Path) -> Result<CacheEntry> {
        let data = tokio::fs::read(path).await?;
        let entry: CacheEntry = bincode::deserialize(&data)?;
        Ok(entry)
    }
    
    /// Save entry to disk
    async fn save_to_disk(&self, path: &Path, entry: &CacheEntry) -> Result<()> {
        let data = bincode::serialize(entry)?;
        tokio::fs::write(path, data).await?;
        Ok(())
    }
    
    /// Compress data
    fn compress(&self, data: &[u8]) -> Result<Vec<u8>> {
        // Simple compression using zstd if available, otherwise no compression
        #[cfg(feature = "compression")]
        {
            let compressed = zstd::encode_all(data, 3)?;
            Ok(compressed)
        }
        #[cfg(not(feature = "compression"))]
        {
            Ok(data.to_vec())
        }
    }
    
    /// Get current timestamp
    fn current_timestamp(&self) -> u64 {
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_secs()
    }
}

/// Cache statistics
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CacheStats {
    /// Number of entries in memory cache
    pub memory_entries: usize,
    /// Number of entries on disk
    pub disk_entries: usize,
    /// Current cache size in bytes
    pub current_size_bytes: u64,
    /// Maximum cache size in bytes
    pub max_size_bytes: u64,
    /// Cache hit rate (0.0 - 1.0)
    pub hit_rate: f64,
}

impl CacheManager {
    /// Create a simple in-memory cache for testing
    pub fn memory_only() -> Self {
        let config = CacheConfig {
            cache_dir: PathBuf::from("/tmp/forge_eval_cache"),
            max_size_bytes: 100 * 1024 * 1024, // 100MB
            ttl_seconds: 60 * 60, // 1 hour
            enable_compression: false,
        };
        
        Self {
            disk_cache_dir: config.cache_dir.join("disk"),
            memory_cache: Arc::new(DashMap::new()),
            current_size: Arc::new(RwLock::new(0)),
            config,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde::{Deserialize, Serialize};
    
    #[derive(Debug, Clone, Serialize, Deserialize)]
    struct TestData {
        value: String,
        number: i32,
    }
    
    #[tokio::test]
    async fn test_cache_set_get() {
        let cache = CacheManager::memory_only();
        
        let test_data = TestData {
            value: "test".to_string(),
            number: 42,
        };
        
        // Set and get
        cache.set("test_key", &test_data).await.unwrap();
        let retrieved: Option<TestData> = cache.get("test_key").await.unwrap();
        
        assert!(retrieved.is_some());
        assert_eq!(retrieved.unwrap().value, "test");
        assert_eq!(retrieved.unwrap().number, 42);
    }
    
    #[tokio::test]
    async fn test_cache_miss() {
        let cache = CacheManager::memory_only();
        
        let retrieved: Option<TestData> = cache.get("nonexistent_key").await.unwrap();
        assert!(retrieved.is_none());
    }
    
    #[tokio::test]
    async fn test_cache_delete() {
        let cache = CacheManager::memory_only();
        
        let test_data = TestData {
            value: "test".to_string(),
            number: 42,
        };
        
        cache.set("test_key", &test_data).await.unwrap();
        cache.delete("test_key").await.unwrap();
        
        let retrieved: Option<TestData> = cache.get("test_key").await.unwrap();
        assert!(retrieved.is_none());
    }
}
