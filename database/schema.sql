-- Sanatan Raksha — reference PostgreSQL schema
-- GENERATED from backend/app/models/ SQLAlchemy metadata by scripts/export_schema.py.
-- This file is NOT applied directly in any deployment path — Alembic
-- (backend/alembic/versions/4928be74285e_initial_schema.py) is the source of truth
-- that actually creates the schema. Regenerate this file with
-- `python scripts/export_schema.py` whenever a model changes, and commit the result.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;   -- pgvector, for document_chunks.embedding
CREATE EXTENSION IF NOT EXISTS postgis;  -- for future geography/geometry use (see docs/KNOWN_LIMITATIONS.md)

CREATE TABLE datasets (
	name VARCHAR(255) NOT NULL, 
	description TEXT, 
	source_name VARCHAR(255) NOT NULL, 
	source_url VARCHAR(1000), 
	license VARCHAR(40) NOT NULL, 
	collection_date TIMESTAMP WITH TIME ZONE, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE document_chunks (
	source_table VARCHAR(64) NOT NULL, 
	source_id UUID NOT NULL, 
	source_title VARCHAR(500) NOT NULL, 
	source_url VARCHAR(1000), 
	chunk_index INTEGER NOT NULL, 
	content TEXT NOT NULL, 
	language VARCHAR(8) NOT NULL, 
	embedding VECTOR(768), 
	embedding_model VARCHAR(128), 
	embedded_at TIMESTAMP WITH TIME ZONE, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_document_chunks_source_table ON document_chunks (source_table);
CREATE INDEX ix_document_chunks_source_id ON document_chunks (source_id);

CREATE TABLE legal_cases (
	case_reference_number VARCHAR(120), 
	court_or_authority_name VARCHAR(255) NOT NULL, 
	title VARCHAR(500) NOT NULL, 
	summary TEXT, 
	source_url VARCHAR(1000), 
	status VARCHAR(64) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_legal_cases_case_reference_number ON legal_cases (case_reference_number);

CREATE TABLE legal_resources (
	title VARCHAR(300) NOT NULL, 
	category VARCHAR(100) NOT NULL, 
	source_organisation VARCHAR(255) NOT NULL, 
	original_url VARCHAR(1000) NOT NULL, 
	publication_date DATE, 
	last_verified_date DATE, 
	short_explanation TEXT NOT NULL, 
	jurisdiction VARCHAR(120) NOT NULL, 
	verification_status VARCHAR(32) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_legal_resources_title ON legal_resources (title);
CREATE INDEX ix_legal_resources_category ON legal_resources (category);

CREATE TABLE users (
	email VARCHAR(255) NOT NULL, 
	hashed_password VARCHAR(255) NOT NULL, 
	full_name VARCHAR(255) NOT NULL, 
	phone_number VARCHAR(32), 
	role VARCHAR(32) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_email_verified BOOLEAN NOT NULL, 
	email_verification_token VARCHAR(255), 
	email_verification_sent_at TIMESTAMP WITH TIME ZONE, 
	password_reset_token VARCHAR(255), 
	password_reset_expires_at TIMESTAMP WITH TIME ZONE, 
	last_login_at TIMESTAMP WITH TIME ZONE, 
	deactivated_at TIMESTAMP WITH TIME ZONE, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE ai_conversations (
	user_id UUID, 
	title VARCHAR(300), 
	language VARCHAR(8) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_ai_conversations_user_id ON ai_conversations (user_id);

CREATE TABLE audit_logs (
	actor_user_id UUID, 
	action VARCHAR(100) NOT NULL, 
	target_table VARCHAR(100), 
	target_id VARCHAR(64), 
	details_json TEXT, 
	ip_address VARCHAR(64), 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE TABLE data_deletion_requests (
	user_id UUID NOT NULL, 
	reason VARCHAR(1000), 
	status VARCHAR(32) NOT NULL, 
	processed_at TIMESTAMP WITH TIME ZONE, 
	processed_by_admin_id UUID, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(processed_by_admin_id) REFERENCES users (id)
);

CREATE INDEX ix_data_deletion_requests_user_id ON data_deletion_requests (user_id);

CREATE TABLE dataset_versions (
	dataset_id UUID NOT NULL, 
	version_label VARCHAR(32) NOT NULL, 
	file_path VARCHAR(1000) NOT NULL, 
	row_count INTEGER, 
	quality_score FLOAT, 
	eligible_for_training BOOLEAN NOT NULL, 
	notes TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id)
);

CREATE INDEX ix_dataset_versions_dataset_id ON dataset_versions (dataset_id);

CREATE TABLE feedback (
	user_id UUID, 
	context_type VARCHAR(64) NOT NULL, 
	context_id UUID NOT NULL, 
	rating INTEGER NOT NULL, 
	comment TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE notifications (
	user_id UUID NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	body TEXT NOT NULL, 
	notification_type VARCHAR(64) NOT NULL, 
	is_read BOOLEAN NOT NULL, 
	link VARCHAR(500), 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE TABLE organisations (
	name VARCHAR(300) NOT NULL, 
	category VARCHAR(100) NOT NULL, 
	description TEXT, 
	state VARCHAR(100), 
	district VARCHAR(100), 
	website VARCHAR(500), 
	contact_email VARCHAR(255), 
	contact_phone VARCHAR(32), 
	contact_publication_consent BOOLEAN NOT NULL, 
	source_url VARCHAR(1000), 
	verification_status VARCHAR(32) NOT NULL, 
	submitted_by_user_id UUID, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(submitted_by_user_id) REFERENCES users (id)
);

CREATE INDEX ix_organisations_name ON organisations (name);
CREATE INDEX ix_organisations_district ON organisations (district);
CREATE INDEX ix_organisations_category ON organisations (category);
CREATE INDEX ix_organisations_state ON organisations (state);

CREATE TABLE temples (
	name VARCHAR(255) NOT NULL, 
	slug VARCHAR(300) NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	address TEXT, 
	latitude FLOAT, 
	longitude FLOAT, 
	coordinates_verified BOOLEAN NOT NULL, 
	heritage_category VARCHAR(32) NOT NULL, 
	historical_period VARCHAR(120), 
	historical_background TEXT, 
	architecture_details TEXT, 
	accessibility_info TEXT, 
	facilities TEXT, 
	official_website VARCHAR(500), 
	verification_status VARCHAR(32) NOT NULL, 
	submitted_by_user_id UUID, 
	verified_by_user_id UUID, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(submitted_by_user_id) REFERENCES users (id), 
	FOREIGN KEY(verified_by_user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX ix_temples_slug ON temples (slug);
CREATE INDEX ix_temples_state ON temples (state);
CREATE INDEX ix_temples_name ON temples (name);
CREATE INDEX ix_temples_district ON temples (district);

CREATE TABLE user_consents (
	user_id UUID NOT NULL, 
	consent_type VARCHAR(64) NOT NULL, 
	granted BOOLEAN NOT NULL, 
	policy_version VARCHAR(32) NOT NULL, 
	ip_address VARCHAR(64), 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_user_consents_user_id ON user_consents (user_id);

CREATE TABLE ai_messages (
	conversation_id UUID NOT NULL, 
	role VARCHAR(16) NOT NULL, 
	content TEXT NOT NULL, 
	citations_json TEXT, 
	model_provider VARCHAR(64), 
	model_name VARCHAR(128), 
	prompt_tokens INTEGER, 
	completion_tokens INTEGER, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(conversation_id) REFERENCES ai_conversations (id)
);

CREATE INDEX ix_ai_messages_conversation_id ON ai_messages (conversation_id);

CREATE TABLE heritage_documents (
	temple_id UUID, 
	title VARCHAR(300) NOT NULL, 
	document_type VARCHAR(64) NOT NULL, 
	language VARCHAR(64), 
	file_path VARCHAR(1000) NOT NULL, 
	ocr_text TEXT, 
	source_attribution VARCHAR(500) NOT NULL, 
	license VARCHAR(64) NOT NULL, 
	copyright_notes TEXT, 
	contributor_user_id UUID, 
	verification_status VARCHAR(32) NOT NULL, 
	research_notes TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(temple_id) REFERENCES temples (id), 
	FOREIGN KEY(contributor_user_id) REFERENCES users (id)
);

CREATE INDEX ix_heritage_documents_temple_id ON heritage_documents (temple_id);

CREATE TABLE incident_reports (
	reporter_user_id UUID, 
	is_anonymous BOOLEAN NOT NULL, 
	reporter_consent_given BOOLEAN NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	incident_date DATE, 
	approximate_location VARCHAR(300) NOT NULL, 
	state VARCHAR(100), 
	district VARCHAR(100), 
	latitude FLOAT, 
	longitude FLOAT, 
	description TEXT NOT NULL, 
	official_complaint_reference VARCHAR(200), 
	relevant_authority VARCHAR(255), 
	temple_id UUID, 
	status VARCHAR(32) NOT NULL, 
	duplicate_of_report_id UUID, 
	is_public BOOLEAN NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(reporter_user_id) REFERENCES users (id), 
	FOREIGN KEY(temple_id) REFERENCES temples (id), 
	FOREIGN KEY(duplicate_of_report_id) REFERENCES incident_reports (id)
);

CREATE INDEX ix_incident_reports_state ON incident_reports (state);
CREATE INDEX ix_incident_reports_district ON incident_reports (district);
CREATE INDEX ix_incident_reports_status ON incident_reports (status);

CREATE TABLE ml_models (
	task_name VARCHAR(100) NOT NULL, 
	version_label VARCHAR(32) NOT NULL, 
	artifact_path VARCHAR(1000) NOT NULL, 
	dataset_version_id UUID, 
	algorithm VARCHAR(100) NOT NULL, 
	hyperparameters_json TEXT, 
	is_active BOOLEAN NOT NULL, 
	trained_at TIMESTAMP WITH TIME ZONE, 
	promoted_at TIMESTAMP WITH TIME ZONE, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_version_id) REFERENCES dataset_versions (id)
);

CREATE INDEX ix_ml_models_task_name ON ml_models (task_name);

CREATE TABLE property_records (
	temple_id UUID, 
	title VARCHAR(300) NOT NULL, 
	description TEXT, 
	record_type VARCHAR(40) NOT NULL, 
	case_reference_number VARCHAR(120), 
	court_or_authority_name VARCHAR(255), 
	source_url VARCHAR(1000), 
	submitted_by_user_id UUID, 
	verification_status VARCHAR(32) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(temple_id) REFERENCES temples (id), 
	FOREIGN KEY(submitted_by_user_id) REFERENCES users (id)
);

CREATE INDEX ix_property_records_temple_id ON property_records (temple_id);

CREATE TABLE record_sources (
	temple_id UUID NOT NULL, 
	source_name VARCHAR(255) NOT NULL, 
	source_url VARCHAR(1000), 
	note TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(temple_id) REFERENCES temples (id)
);

CREATE INDEX ix_record_sources_temple_id ON record_sources (temple_id);

CREATE TABLE ml_model_metrics (
	model_id UUID NOT NULL, 
	metric_name VARCHAR(64) NOT NULL, 
	metric_value FLOAT NOT NULL, 
	split VARCHAR(16) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(model_id) REFERENCES ml_models (id)
);

CREATE INDEX ix_ml_model_metrics_model_id ON ml_model_metrics (model_id);

CREATE TABLE ml_training_jobs (
	task_name VARCHAR(100) NOT NULL, 
	dataset_version_id UUID, 
	status VARCHAR(32) NOT NULL, 
	triggered_by_user_id UUID, 
	log_output TEXT, 
	resulting_model_id UUID, 
	started_at TIMESTAMP WITH TIME ZONE, 
	finished_at TIMESTAMP WITH TIME ZONE, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(dataset_version_id) REFERENCES dataset_versions (id), 
	FOREIGN KEY(triggered_by_user_id) REFERENCES users (id), 
	FOREIGN KEY(resulting_model_id) REFERENCES ml_models (id)
);

CREATE TABLE property_record_audit (
	property_record_id UUID NOT NULL, 
	changed_by_user_id UUID, 
	change_description TEXT NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(property_record_id) REFERENCES property_records (id), 
	FOREIGN KEY(changed_by_user_id) REFERENCES users (id)
);

CREATE INDEX ix_property_record_audit_property_record_id ON property_record_audit (property_record_id);

CREATE TABLE property_record_documents (
	property_record_id UUID NOT NULL, 
	file_path VARCHAR(1000) NOT NULL, 
	extracted_text TEXT, 
	extracted_metadata TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(property_record_id) REFERENCES property_records (id)
);

CREATE INDEX ix_property_record_documents_property_record_id ON property_record_documents (property_record_id);

CREATE TABLE report_evidence (
	report_id UUID NOT NULL, 
	file_path VARCHAR(1000) NOT NULL, 
	mime_type VARCHAR(100) NOT NULL, 
	file_size_bytes INTEGER NOT NULL, 
	scan_status VARCHAR(32) NOT NULL, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(report_id) REFERENCES incident_reports (id)
);

CREATE INDEX ix_report_evidence_report_id ON report_evidence (report_id);

CREATE TABLE report_verification (
	report_id UUID NOT NULL, 
	moderator_user_id UUID NOT NULL, 
	previous_status VARCHAR(32) NOT NULL, 
	new_status VARCHAR(32) NOT NULL, 
	notes TEXT, 
	id UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(report_id) REFERENCES incident_reports (id), 
	FOREIGN KEY(moderator_user_id) REFERENCES users (id)
);

CREATE INDEX ix_report_verification_report_id ON report_verification (report_id);
