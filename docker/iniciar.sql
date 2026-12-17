\set ON_ERROR_STOP on
\getenv clave_muestra SAMPLE_DB_PASSWORD
CREATE ROLE firered_sample LOGIN PASSWORD :'clave_muestra' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE firered_ecommerce OWNER firered_sample;
REVOKE CONNECT ON DATABASE firered_ecommerce FROM PUBLIC;
