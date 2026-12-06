"""Prepare ignored local runtime files for Astro's shared include mount."""

import os
import shutil
from pathlib import Path

from dotenv import dotenv_values


AIRFLOW_DIR = Path(__file__).resolve().parent
PROJECT_DIR = AIRFLOW_DIR.parent
settings = dotenv_values(PROJECT_DIR / '.env')
required = [
    'SNOWFLAKE_ACCOUNT', 'SNOWFLAKE_USER', 'SNOWFLAKE_ROLE',
    'SNOWFLAKE_WAREHOUSE', 'SNOWFLAKE_PRIVATE_KEY_PATH',
]
for name in required:
    if not settings.get(name):
        raise ValueError(f'Missing {name} in the project .env')

key_path = Path(settings['SNOWFLAKE_PRIVATE_KEY_PATH']).expanduser()
if not key_path.is_file():
    raise FileNotFoundError('The pipeline private key file does not exist.')

runtime = AIRFLOW_DIR / 'include' / 'runtime'
secrets = AIRFLOW_DIR / 'include' / 'secrets'
runtime.mkdir(parents=True, exist_ok=True)
secrets.mkdir(parents=True, exist_ok=True)
os.chmod(secrets, 0o700)

# Copy code only, not local data, generated files, or credentials from dbt.
shutil.copytree(PROJECT_DIR / 'src', runtime / 'src', dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
shutil.copytree(PROJECT_DIR / 'dbt', runtime / 'dbt', dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('target', 'logs', 'dbt_packages', 'profiles.yml', '.user.yml'))
shutil.copy2(PROJECT_DIR / 'dbt' / 'profiles.yml.example', runtime / 'dbt' / 'profiles.yml')

container_key = secrets / 'pipeline_key.p8'
shutil.copyfile(key_path, container_key)
os.chmod(container_key, 0o600)
settings['SNOWFLAKE_PRIVATE_KEY_PATH'] = '/usr/local/airflow/include/secrets/pipeline_key.p8'
settings['SNOWFLAKE_DATABASE'] = 'FOOD_RECALL_DB'
settings['SNOWFLAKE_SCHEMA'] = 'RAW'

# Use the working pipeline credentials, not the read-only dashboard user.
env_path = runtime / '.env'
with env_path.open('w') as file:
    for name in required + ['SNOWFLAKE_DATABASE', 'SNOWFLAKE_SCHEMA', 'SNOWFLAKE_PRIVATE_KEY_PASSPHRASE']:
        value = str(settings.get(name) or '').replace('\\', '\\\\').replace("'", "\\'")
        file.write(f"{name}='{value}'\n")
os.chmod(env_path, 0o600)
print('Prepared local pipeline code and credentials. No credentials printed.')
print('Run this helper again after changing scripts, dbt files, or pipeline credentials.')
