import subprocess
import time
import os

def wait_for_postgres(host, max_retries=5, delay_seconds=5):
    retries = 0
    while retries < max_retries:
        try:
            # runs 'pg_isready -h <host>' inside the container
            result = subprocess.run(
                ["pg_isready", "-h", host], check=True, capture_output=True, text=True)
            if "accepting connections" in result.stdout:
                print("Successfully connected to postgres")
                return True
        except subprocess.CalledProcessError as e:
            print(f"Error connecting to postgres: {e}")
            retries += 1
            print(
                f"Retrying in {delay_seconds} seconds... (Attempt {retries}/{max_retries}")
            time.sleep(delay_seconds)
    print("Max retries reached. Exiting")
    return False

# Wait for both databases
if not wait_for_postgres(host="source_postgres"): exit(1)
if not wait_for_postgres(host="destination_postgres"): exit(1)


print("Starting ELT Script...")

source_config = {
    'dbname': 'source_db',
    'user': os.environ["POSTGRES_USER"],
    'password': os.environ["POSTGRES_PASSWORD"],
    'host': 'source_postgres',
}

destination_config = {
    'dbname': 'destination_db',
    'user': os.environ["POSTGRES_USER"],
    'password': os.environ["POSTGRES_PASSWORD"],
    'host': 'destination_postgres',
}

# 1. Dump data from source
dump_command = [
    'pg_dump',
    '-h', source_config['host'],
    '-U', source_config['user'],
    '-d', source_config['dbname'],
    '-f', 'data_dump.sql',
    '-w'
]

subprocess_env = dict(PGPASSWORD=source_config['password'])

subprocess.run(dump_command, env=subprocess_env, check=True)

# 2. Load into destination
load_command =  [
    'psql',
    '-h', destination_config['host'],
    '-U', destination_config['user'],
    '-d', destination_config['dbname'],
    '-a', '-f', 'data_dump.sql',
]

subprocess_env = dict(PGPASSWORD=destination_config['password'])

subprocess.run(load_command, env=subprocess_env, check=True)

print("Ending ELT Script...")