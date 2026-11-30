"""Create private homelab environment files once; never print their secrets."""
import os
import pathlib
import secrets
import sys

directory = pathlib.Path(sys.argv[1]).resolve()
directory.mkdir(parents=True, exist_ok=True, mode=0o700)
os.chmod(directory, 0o700)
targets = [directory / 'database.env', directory / 'backend.env']
if any(target.exists() for target in targets):
    raise SystemExit('Configuration already exists; refusing to replace credentials.')
database_password = secrets.token_hex(24)
files = [
    '\n'.join(['MYSQL_DATABASE=greentab', 'MYSQL_USER=greentab',
               'MYSQL_PASSWORD=' + database_password,
               'MYSQL_ROOT_PASSWORD=' + secrets.token_hex(32), '']),
    '\n'.join(['SPRING_DATASOURCE_URL=jdbc:mysql://db:3306/greentab?sslMode=REQUIRED&serverTimezone=America/Sao_Paulo',
               'SPRING_DATASOURCE_USERNAME=greentab', 'SPRING_DATASOURCE_PASSWORD=' + database_password,
               'APP_USER_1_USERNAME=admin', 'APP_USER_1_PASSWORD=' + secrets.token_urlsafe(18), ''])
]
for target, content in zip(targets, files):
    with target.open('x', encoding='utf-8') as stream:
        os.chmod(target, 0o600)
        stream.write(content)
print('Private configuration created. Administrator username: admin.')
