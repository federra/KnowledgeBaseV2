\set ON_ERROR_STOP on

\if :{?application_role}
\else
\echo 'Missing required psql variable: application_role'
\quit
\endif

SELECT format(
    'REVOKE ALL PRIVILEGES ON SCHEMA %I FROM %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec

SELECT format(
    'GRANT USAGE ON SCHEMA %I TO %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec

SELECT format(
    'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA %I FROM %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec

SELECT format(
    'GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA %I TO %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec

SELECT format(
    'ALTER DEFAULT PRIVILEGES IN SCHEMA %I REVOKE ALL ON TABLES FROM %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec

SELECT format(
    'ALTER DEFAULT PRIVILEGES IN SCHEMA %I '
    'GRANT SELECT, INSERT, UPDATE ON TABLES TO %I',
    schema_name,
    :'application_role'
)
FROM (
    VALUES ('kb_source'), ('kb_content'), ('kb_analysis'), ('kb_decision')
) AS business_schemas(schema_name)
\gexec
