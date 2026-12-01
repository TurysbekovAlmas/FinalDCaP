CREATE TABLE IF NOT EXISTS remote_jobs (
    job_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT 'Worldwide',
    salary_min REAL,
    salary_max REAL,
    tags TEXT,
    posted_at TEXT,
    job_url TEXT,
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_remote_jobs_company ON remote_jobs(company);
CREATE INDEX IF NOT EXISTS idx_remote_jobs_posted_at ON remote_jobs(posted_at);