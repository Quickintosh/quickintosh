"""Resolve presentation language without importing Qt or accessing account state."""
import json
import os
from pathlib import Path


def normalize_language(value):
    if not isinstance(value, str):
        return None
    code = value.replace('-', '_').split('.', 1)[0].split('@', 1)[0].lower()
    return 'pt_BR' if code == 'pt' or code.startswith('pt_') else next(
        (lang for lang in ('en', 'es') if code == lang or code.startswith(lang + '_')), None)


def shell_language(config_home=None, environ=None):
    env = os.environ if environ is None else environ
    base = Path(config_home) if config_home is not None else Path(env.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    try:
        config = json.loads((base / 'quickintosh' / 'shell-config.json').read_text())
        general = config.get('general', {}) if isinstance(config, dict) else {}
        selected = normalize_language(general.get('language')) if isinstance(general, dict) else None
        if selected:
            return selected
    except (OSError, ValueError, TypeError):
        pass
    # auto (and unsupported/missing selections) follows the system locale.
    return normalize_language(env.get('LC_ALL') or env.get('LC_MESSAGES') or env.get('LANG')) or 'en'


def language_script(language):
    """Update only presentation; never navigate/reload a conversation."""
    return 'window.quickintoshSetLanguage?.(' + json.dumps(language) + ')'
