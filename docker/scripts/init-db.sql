-- PostgreSQL initialization script for chat application
-- This script runs automatically when the database container starts

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create pg_trgm indexes after tables are created by Alembic
-- This will be executed by a separate migration script
