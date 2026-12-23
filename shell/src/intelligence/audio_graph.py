"""PipeWire graph primitives shared by Intelligence and Settings."""
import json
import subprocess


def graph():
    return json.loads(subprocess.check_output(['pw-dump'], text=True, timeout=3))


def links(rows):
    return {(row['info']['output-port-id'], row['info']['input-port-id'])
            for row in rows if row['type'].endswith(':Link') and row.get('info')}
