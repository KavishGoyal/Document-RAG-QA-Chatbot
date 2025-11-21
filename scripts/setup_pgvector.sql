-- PostgreSQL pgvector Extension Setup
-- This script sets up the pgvector extension and optimizes for vector operations

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify extension is installed
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';

-- Create vector distance operator functions if needed
-- pgvector provides these operators:
-- <-> : L2 distance (Euclidean)
-- <#> : Inner product (negative for maximum inner product search)
-- <=> : Cosine distance

-- Create helper function for vector operations
CREATE OR REPLACE FUNCTION cosine_similarity(a vector, b vector)
RETURNS float AS $$
BEGIN
    RETURN 1 - (a <=> b);
END;
$$ LANGUAGE plpgsql IMMUTABLE STRICT PARALLEL SAFE;

-- Create helper function for L2 distance
CREATE OR REPLACE FUNCTION euclidean_distance(a vector, b vector)
RETURNS float AS $$
BEGIN
    RETURN a <-> b;
END;
$$ LANGUAGE plpgsql IMMUTABLE STRICT PARALLEL SAFE;

-- Performance optimization settings for pgvector
-- Adjust these based on your dataset size and RAM

-- For IVFFlat index (Inverted File with Flat compression)
-- Lists parameter: sqrt(rows) is a good starting point
-- For 10,000 vectors: lists = 100
-- For 100,000 vectors: lists = 316
-- For 1,000,000 vectors: lists = 1000

-- Set maintenance work memory for index creation
SET maintenance_work_mem = '512MB';

-- Set work memory for queries
SET work_mem = '64MB';

-- Enable parallel query execution
SET max_parallel_workers_per_gather = 4;

-- Create custom index types based on use case

-- IVFFlat index (good balance of speed and accuracy)
-- Use this for cosine similarity searches
COMMENT ON INDEX document_chunks_embedding_idx IS 
'IVFFlat index for fast approximate nearest neighbor search using cosine similarity';

-- Additional performance tips:
-- 1. Increase shared_buffers in postgresql.conf for better caching
-- 2. Set effective_cache_size to ~75% of available RAM
-- 3. Use connection pooling (PgBouncer) for production
-- 4. Consider partitioning large tables

-- Create function to analyze vector distribution
CREATE OR REPLACE FUNCTION analyze_vector_stats(table_name text, column_name text)
RETURNS TABLE(
    total_vectors bigint,
    avg_dimension_value float,
    min_dimension_value float,
    max_dimension_value float
) AS $$
BEGIN
    RETURN QUERY EXECUTE format(
        'SELECT 
            COUNT(*),
            AVG((SELECT AVG(v) FROM unnest(%I) v)),
            MIN((SELECT MIN(v) FROM unnest(%I) v)),
            MAX((SELECT MAX(v) FROM unnest(%I) v))
        FROM %I',
        column_name, column_name, column_name, table_name
    );
END;
$$ LANGUAGE plpgsql;

-- Create function to find optimal lists parameter for IVFFlat
CREATE OR REPLACE FUNCTION suggest_ivfflat_lists(table_name text, column_name text)
RETURNS integer AS $$
DECLARE
    row_count bigint;
    suggested_lists integer;
BEGIN
    EXECUTE format('SELECT COUNT(*) FROM %I', table_name) INTO row_count;
    
    -- Use square root of row count
    suggested_lists := GREATEST(FLOOR(SQRT(row_count))::integer, 10);
    
    RETURN suggested_lists;
END;
$$ LANGUAGE plpgsql;

-- Create function to rebuild index with optimal parameters
CREATE OR REPLACE FUNCTION rebuild_vector_index(
    table_name text,
    column_name text,
    index_name text DEFAULT NULL
)
RETURNS text AS $$
DECLARE
    lists_param integer;
    idx_name text;
    result text;
BEGIN
    -- Get suggested lists parameter
    lists_param := suggest_ivfflat_lists(table_name, column_name);
    
    -- Generate index name if not provided
    IF index_name IS NULL THEN
        idx_name := table_name || '_' || column_name || '_idx';
    ELSE
        idx_name := index_name;
    END IF;
    
    -- Drop existing index if exists
    EXECUTE format('DROP INDEX IF EXISTS %I', idx_name);
    
    -- Create new index
    EXECUTE format(
        'CREATE INDEX %I ON %I USING ivfflat (%I vector_cosine_ops) WITH (lists = %s)',
        idx_name, table_name, column_name, lists_param
    );
    
    result := format('Index %I created with lists=%s', idx_name, lists_param);
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Create function to monitor index usage
CREATE OR REPLACE FUNCTION monitor_vector_index_usage()
RETURNS TABLE(
    schemaname text,
    tablename text,
    indexname text,
    idx_scan bigint,
    idx_tup_read bigint,
    idx_tup_fetch bigint
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.schemaname::text,
        s.tablename::text,
        s.indexrelname::text,
        s.idx_scan,
        s.idx_tup_read,
        s.idx_tup_fetch
    FROM pg_stat_user_indexes s
    JOIN pg_index i ON s.indexrelid = i.indexrelid
    WHERE i.indisvalid = true
    AND s.indexrelname LIKE '%embedding%'
    ORDER BY s.idx_scan DESC;
END;
$$ LANGUAGE plpgsql;

-- Create function to estimate index size
CREATE OR REPLACE FUNCTION estimate_vector_index_size(table_name text, column_name text)
RETURNS text AS $$
DECLARE
    row_count bigint;
    vector_dim integer;
    estimated_size bigint;
    size_text text;
BEGIN
    -- Get row count
    EXECUTE format('SELECT COUNT(*) FROM %I', table_name) INTO row_count;
    
    -- Get vector dimension
    EXECUTE format(
        'SELECT vector_dims(%I) FROM %I LIMIT 1',
        column_name, table_name
    ) INTO vector_dim;
    
    -- Estimate size (rough calculation)
    -- Each vector: dimension * 4 bytes (float) + overhead
    estimated_size := row_count * vector_dim * 4 * 1.5; -- 1.5x for index overhead
    
    -- Format size
    IF estimated_size < 1024 THEN
        size_text := estimated_size || ' bytes';
    ELSIF estimated_size < 1024 * 1024 THEN
        size_text := ROUND(estimated_size / 1024.0, 2) || ' KB';
    ELSIF estimated_size < 1024 * 1024 * 1024 THEN
        size_text := ROUND(estimated_size / (1024.0 * 1024.0), 2) || ' MB';
    ELSE
        size_text := ROUND(estimated_size / (1024.0 * 1024.0 * 1024.0), 2) || ' GB';
    END IF;
    
    RETURN size_text;
END;
$$ LANGUAGE plpgsql;

-- Create view for vector index health
CREATE OR REPLACE VIEW vector_index_health AS
SELECT 
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) as index_size,
    idx_scan as scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched,
    CASE 
        WHEN idx_scan = 0 THEN 'Unused'
        WHEN idx_scan < 100 THEN 'Low Usage'
        WHEN idx_scan < 1000 THEN 'Medium Usage'
        ELSE 'High Usage'
    END as usage_status
FROM pg_stat_user_indexes
WHERE indexrelname LIKE '%embedding%'
ORDER BY idx_scan DESC;

-- Maintenance commands
-- Run these periodically for optimal performance

-- VACUUM and ANALYZE for statistics
COMMENT ON FUNCTION analyze_vector_stats IS 
'Run VACUUM ANALYZE on vector tables regularly to maintain statistics';

-- Example maintenance schedule:
-- Daily: VACUUM ANALYZE document_chunks;
-- Weekly: REINDEX INDEX document_chunks_embedding_idx;
-- Monthly: Full database VACUUM FULL (during maintenance window)

-- Performance monitoring queries

-- Check index bloat
CREATE OR REPLACE VIEW index_bloat_check AS
SELECT
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size,
    idx_scan,
    CASE 
        WHEN idx_scan = 0 THEN 'Consider dropping - never used'
        WHEN pg_relation_size(indexrelid) > 100 * 1024 * 1024 
             AND idx_scan < 100 THEN 'Consider rebuilding - large and rarely used'
        ELSE 'OK'
    END AS recommendation
FROM pg_stat_user_indexes
WHERE indexrelname LIKE '%embedding%';

-- Success message
DO $$
BEGIN
    RAISE NOTICE 'pgvector setup completed successfully!';
    RAISE NOTICE 'Use these functions:';
    RAISE NOTICE '  - cosine_similarity(a, b): Calculate cosine similarity';
    RAISE NOTICE '  - euclidean_distance(a, b): Calculate L2 distance';
    RAISE NOTICE '  - suggest_ivfflat_lists(table, column): Get optimal lists parameter';
    RAISE NOTICE '  - rebuild_vector_index(table, column): Rebuild index with optimal settings';
    RAISE NOTICE '  - monitor_vector_index_usage(): Monitor index performance';
    RAISE NOTICE '  - estimate_vector_index_size(table, column): Estimate index size';
    RAISE NOTICE 'Use these views:';
    RAISE NOTICE '  - vector_index_health: Check index health';
    RAISE NOTICE '  - index_bloat_check: Check for index bloat';
END $$;