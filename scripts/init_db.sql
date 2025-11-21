-- Initialize PostgreSQL database with pgvector extension

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create documents table
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(500) NOT NULL,
    file_path VARCHAR(1000),
    content_type VARCHAR(100),
    file_size INTEGER,
    page_count INTEGER,
    category VARCHAR(100),
    metadata JSONB,
    upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processed VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Create document_chunks table with vector embeddings
CREATE TABLE IF NOT EXISTS document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    page_number INTEGER,
    embedding vector(384),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Create queries table
CREATE TABLE IF NOT EXISTS queries (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(100),
    query_text TEXT NOT NULL,
    query_embedding vector(384),
    category VARCHAR(100),
    retrieved_doc_ids JSONB,
    answer TEXT,
    confidence_score FLOAT,
    response_time FLOAT,
    feedback VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create agent_logs table
CREATE TABLE IF NOT EXISTS agent_logs (
    id SERIAL PRIMARY KEY,
    query_id INTEGER,
    agent_name VARCHAR(100) NOT NULL,
    action VARCHAR(200),
    input_data JSONB,
    output_data JSONB,
    execution_time FLOAT,
    status VARCHAR(20),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE SET NULL
);

-- Create indexes for better performance

-- Index for vector similarity search using IVFFlat
CREATE INDEX IF NOT EXISTS idx_chunk_embedding ON document_chunks 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Index for document lookup
CREATE INDEX IF NOT EXISTS idx_document_id ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_document_category ON documents(category);
CREATE INDEX IF NOT EXISTS idx_document_processed ON documents(processed);

-- Index for query history
CREATE INDEX IF NOT EXISTS idx_query_created ON queries(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_query_user ON queries(user_id);
CREATE INDEX IF NOT EXISTS idx_query_category ON queries(category);

-- Index for agent logs
CREATE INDEX IF NOT EXISTS idx_agent_query ON agent_logs(query_id);
CREATE INDEX IF NOT EXISTS idx_agent_name ON agent_logs(agent_name);

-- Create function for updating updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for documents table
CREATE TRIGGER update_documents_updated_at 
BEFORE UPDATE ON documents 
FOR EACH ROW 
EXECUTE FUNCTION update_updated_at_column();

-- Insert sample categories for reference
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO categories (name, description) VALUES
('legal', 'Legal documents, contracts, agreements'),
('finance', 'Financial reports, statements, budgets'),
('science', 'Research papers, studies, experiments'),
('medical', 'Medical records, diagnoses, treatments'),
('technical', 'Technical specifications, architectures'),
('business', 'Business plans, strategies, reports'),
('general', 'General purpose documents')
ON CONFLICT (name) DO NOTHING;

-- Create view for document statistics
CREATE OR REPLACE VIEW document_stats AS
SELECT 
    category,
    COUNT(*) as total_documents,
    SUM(page_count) as total_pages,
    COUNT(*) FILTER (WHERE processed = 'completed') as processed_documents,
    COUNT(*) FILTER (WHERE processed = 'pending') as pending_documents,
    COUNT(*) FILTER (WHERE processed = 'failed') as failed_documents,
    AVG(page_count) as avg_pages_per_doc
FROM documents
GROUP BY category;

-- Create view for query statistics
CREATE OR REPLACE VIEW query_stats AS
SELECT 
    DATE(created_at) as query_date,
    COUNT(*) as total_queries,
    AVG(confidence_score) as avg_confidence,
    AVG(response_time) as avg_response_time,
    COUNT(*) FILTER (WHERE feedback = 'positive') as positive_feedback,
    COUNT(*) FILTER (WHERE feedback = 'negative') as negative_feedback
FROM queries
GROUP BY DATE(created_at)
ORDER BY query_date DESC;

-- Grant permissions (adjust as needed)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;